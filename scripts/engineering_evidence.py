#!/usr/bin/env python3
"""Read-only Git scope and handoff checks; no provider or remote calls."""

import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET


def git(root, *args, input_data=None):
    return subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-C", str(root), *args],
        check=True, capture_output=True, input=input_data,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
    ).stdout


def paths(raw):
    return [item.decode("utf-8", "surrogateescape") for item in raw.split(b"\0") if item]


def repository_root(project):
    return Path(git(project, "rev-parse", "--show-toplevel").decode("utf-8").rstrip("\r\n"))


def snapshot(project):
    root = repository_root(project)
    entries = paths(git(root, "ls-files", "-v", "-z"))
    if any(entry[0].islower() or entry[0] == "S" for entry in entries):
        raise ValueError("Git index has assume-unchanged or skip-worktree entries")
    try:
        filters = git(root, "config", "--null", "--name-only", "--get-regexp",
                      r"^filter\..*\.(clean|process)$")
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 1:
            raise
    else:
        drivers = {key[7:].rsplit(".", 1)[0] for key in paths(filters)}
        tracked = git(root, "ls-files", "--cached", "-z")
        attrs = git(root, "check-attr", "--stdin", "-z", "filter", input_data=tracked)
        values = (value.decode("utf-8", "surrogateescape") for value in attrs.split(b"\0")[2::3])
        if any(value in drivers for value in values):
            raise ValueError("external Git filters are not supported")
    head = git(root, "rev-parse", "HEAD").decode("ascii").strip()
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").decode("utf-8").strip()
    common = ("--no-ext-diff", "--no-textconv", "--no-renames", "--ignore-submodules=dirty")
    diff_options = ("--binary", *common)
    staged = git(root, "diff", *diff_options, "--cached", head, "--")
    unstaged = git(root, "diff", *diff_options, "--")
    untracked = paths(git(root, "ls-files", "-z", "--others", "--exclude-standard"))
    modified = paths(git(root, "diff", *common, "--name-only", "-z", head, "--"))
    modified += paths(git(root, "diff", *common, "--cached", "--name-only", "-z", head, "--"))
    conflicts = paths(git(root, "diff", *common, "--name-only", "--diff-filter=U", "-z", "--"))
    return {
        "revision": head,
        "branch": branch,
        "paths": sorted(set(modified + untracked)),
        "untracked": sorted(untracked),
        "conflicts": sorted(set(conflicts)),
        "staged_sha256": hashlib.sha256(staged).hexdigest(),
        "unstaged_sha256": hashlib.sha256(unstaged).hexdigest(),
    }


def scope(state, allow):
    unexpected = sorted(set(state["paths"]) - set(allow))
    return {
        "status": "FAIL" if unexpected or state["conflicts"] else "PASS",
        "unexpected": unexpected,
        "conflicts": state["conflicts"],
    }


def verify_handoff(record, current, project=None, artifacts=None):
    if (not isinstance(record, dict) or type(record.get("schema_version")) is not int
            or record["schema_version"] not in {1, 2}):
        return {"status": "FAIL", "reason": "unsupported handoff schema"}
    previous = record.get("git")
    if previous != current:
        return {"status": "FAIL", "reason": "handoff Git state differs"}
    if current["conflicts"]:
        return {"status": "FAIL", "reason": "unresolved conflicts"}
    if current["untracked"]:
        return {"status": "BLOCKED", "reason": "untracked file contents are not verified"}
    if record["schema_version"] == 2:
        return verify_continuation(record, project, artifacts)
    return {"status": "PASS", "reason": "Git state matches; narrative and test claims were not verified"}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def invalid_constant(_value):
    raise ValueError("nonstandard JSON number")


def read_json(path):
    with path.open("rb") as stream:
        raw = stream.read(4_000_001)
    if len(raw) > 4_000_000:
        raise ValueError("oversize JSON")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                      parse_constant=invalid_constant, parse_float=Decimal)


def local_file(root, name):
    candidate = Path(name)
    if candidate.anchor or ".." in candidate.parts or "\\" in name or ":" in name:
        raise ValueError("expected a portable relative path")
    root = root.resolve()
    resolved = (root / candidate).resolve()
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise ValueError("missing or out-of-scope artifact")
    return resolved


def verify_continuation(record, project, artifacts):
    try:
        if project is None or artifacts is None:
            raise ValueError("v2 requires project and artifact roots")
        root = repository_root(project)
        base = record["base_revision"]
        if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", base):
            raise ValueError("invalid base commit")
        git(root, "merge-base", "--is-ancestor", base, record["git"]["revision"])
        if any(entry.startswith("160000 ") for entry in paths(git(root, "ls-files", "--stage", "-z"))):
            return {"status": "BLOCKED", "reason": "submodule content is not attested"}
        for key in ("objective", "next_action"):
            if not isinstance(record[key], str) or not record[key].strip():
                raise ValueError("missing continuation text")
        if not isinstance(record["prior_fixes"], list) or not isinstance(record["open_findings"], list):
            raise ValueError("missing fix or finding list")
        for fix in record["prior_fixes"]:
            if not isinstance(fix, str) or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", fix):
                raise ValueError("invalid prior fix commit")
            git(root, "merge-base", "--is-ancestor", fix, record["git"]["revision"])
        for finding in record["open_findings"]:
            if (finding["severity"] not in {"P0", "P1", "P2", "P3"}
                    or not isinstance(finding["summary"], str) or not finding["summary"].strip()):
                raise ValueError("invalid finding")
        if not isinstance(record["regressions"], list) or not record["regressions"]:
            raise ValueError("missing regression evidence")
        seen = set()
        red_green = 0
        for entry in record["regressions"]:
            key = tuple(entry["case"])
            if (not isinstance(entry["case"], list) or len(key) != 2
                    or not all(isinstance(x, str) for x in key) or key in seen):
                raise ValueError("invalid or repeated regression ID")
            seen.add(key)
            reports = []
            for side in ("baseline", "patched"):
                artifact = local_file(artifacts, entry[side]["path"])
                with artifact.open("rb") as stream:
                    raw = stream.read(4_000_001)
                if len(raw) > 4_000_000 or hashlib.sha256(raw).hexdigest() != entry[side]["sha256"]:
                    raise ValueError("regression report integrity mismatch")
                reports.append(junit_data(raw))
            if (reports[0].get(key) not in {"error", "failure"}
                    or reports[1].get(key) != "passed"
                    or compare_junit(*reports)["status"] != "PASS"):
                raise ValueError("red-green proof absent or suite comparison blocked")
            red_green += 1
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError, ET.ParseError):
        return {"status": "FAIL", "reason": "invalid continuation or evidence"}
    blockers = sum(item["severity"] in {"P0", "P1"} for item in record["open_findings"])
    return {"status": "BLOCKED" if blockers else "PASS", "red_green_cases": red_green,
            "critical_findings": blockers,
            "scope": "continuation integrity only; provenance, fix behavior and approval not attested"}


def vector_diff(expected, actual):
    if not isinstance(expected, dict) or not isinstance(actual, dict) or not expected:
        raise ValueError("expected nonempty case map and actual case map")
    def equivalent(left, right):
        if type(left) in (int, Decimal) and type(right) in (int, Decimal):
            return left == right
        if type(left) is not type(right):
            return False
        if isinstance(left, dict):
            return left.keys() == right.keys() and all(equivalent(left[key], right[key]) for key in left)
        if isinstance(left, list):
            return len(left) == len(right) and all(equivalent(x, y) for x, y in zip(left, right))
        return left == right

    missing = sorted(expected.keys() - actual.keys())
    extra = sorted(actual.keys() - expected.keys())
    mismatched = sorted(k for k in expected.keys() & actual.keys()
                        if not equivalent(expected[k], actual[k]))
    return {"status": "FAIL" if missing or extra or mismatched else "PASS",
            "missing": missing, "extra": extra, "mismatched": mismatched}


def junit_cases(report):
    with report.open("rb") as stream:
        return junit_data(stream.read(4_000_001))


def junit_data(data):
    if len(data) > 4_000_000:
        raise ValueError("JUnit report exceeds the size limit")
    # Parse UTF-8 only and reject DTDs before XML entity expansion.
    source = data.decode("utf-8-sig")
    if "\x00" in source or "<!DOCTYPE" in source:
        raise ValueError("unsupported JUnit encoding or document type")
    root = ET.fromstring(source)
    if root.tag not in {"testsuite", "testsuites"}:
        raise ValueError("expected a JUnit testsuite")
    result = {}
    def visit(suite):
        counts = Counter()
        for case in suite:
            if case.tag in {"testsuite", "testsuites"}:
                counts.update(visit(case))
            elif case.tag == "testcase" and suite.tag == "testsuite":
                name = case.get("name")
                if not name:
                    raise ValueError("missing JUnit test name")
                key = (case.get("classname", ""), name)
                if any(node.tag not in {"error", "failure", "skipped", "system-out", "system-err", "properties"}
                       for node in case):
                    raise ValueError("unexpected JUnit testcase child")
                states = [node.tag for node in case if node.tag in {"error", "failure", "skipped"}]
                if key in result or len(states) > 1:
                    raise ValueError("ambiguous JUnit case")
                result[key] = states[0] if states else "passed"
                counts[result[key]] += 1
            elif case.tag not in {"properties", "system-out", "system-err"}:
                raise ValueError("unexpected JUnit suite child")
        totals = {"tests": sum(counts.values()), "failures": counts["failure"],
                  "errors": counts["error"], "skipped": counts["skipped"]}
        for key, number in totals.items():
            if key in suite.attrib and int(suite.attrib[key]) != number:
                raise ValueError("inconsistent JUnit suite totals")
        return counts

    visit(root)
    if not result:
        raise ValueError("JUnit report contains no cases")
    return result


def compare_junit(before, after):
    adverse = {"error", "failure"}
    removed = sorted(before.keys() - after.keys())
    new_failures = sorted(key for key, state in after.items()
                          if state in adverse and before.get(key) not in adverse)
    persistent = sorted(key for key, state in after.items()
                        if state in adverse and before.get(key) in adverse)
    recovered = sorted(key for key, state in after.items()
                       if state == "passed" and before.get(key) in adverse)
    skipped = sorted(key for key, state in after.items()
                     if state == "skipped" and before.get(key) != "skipped")
    after_passes = sum(state == "passed" for state in after.values())
    return {
        "status": "FAIL" if new_failures else "BLOCKED" if removed or persistent or skipped or not after_passes else "PASS",
        "new_failures": new_failures,
        "persistent_failures": persistent,
        "recovered": recovered,
        "removed": removed,
        "newly_skipped": skipped,
        "baseline_skipped": sum(state == "skipped" for state in before.values()),
        "after_skipped": sum(state == "skipped" for state in after.values()),
        "after_observed_passes": after_passes,
        "scope": "report comparison only; execution provenance not verified",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=".")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("snapshot")
    scope_command = commands.add_parser("scope")
    scope_command.add_argument("--allow", action="append", default=[])
    verify = commands.add_parser("verify-handoff")
    verify.add_argument("record", type=Path)
    compare = commands.add_parser("compare-junit")
    compare.add_argument("baseline", type=Path)
    compare.add_argument("patched", type=Path)
    vectors = commands.add_parser("compare-vectors")
    vectors.add_argument("expected", type=Path)
    vectors.add_argument("actual", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "compare-junit":
            result = compare_junit(junit_cases(args.baseline), junit_cases(args.patched))
        elif args.command == "compare-vectors":
            result = vector_diff(read_json(args.expected), read_json(args.actual))
        else:
            state = snapshot(args.project)
            if args.command == "snapshot":
                result = {"schema_version": 1, "git": state}
            elif args.command == "scope":
                result = scope(state, args.allow)
            else:
                result = verify_handoff(read_json(args.record), state, Path(args.project), args.record.parent)
    except (OSError, subprocess.CalledProcessError, ValueError, ET.ParseError, RecursionError, InvalidOperation) as exc:
        result = {"status": "BLOCKED", "reason": type(exc).__name__}
    print(json.dumps(result, indent=2))
    return {"FAIL": 1, "BLOCKED": 2}.get(result.get("status"), 0)


if __name__ == "__main__":
    raise SystemExit(main())
