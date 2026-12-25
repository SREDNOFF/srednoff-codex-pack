"""Offline catalog evidence, discovery duplication and upstream drift diagnostics."""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re

from skill_catalog import ROOT, SKILLS, audit, index, is_discovery_candidate, metadata, parse_metadata, print_cli_diagnostic, resource_entries, save_json

DATA = ROOT / ".codex/srednoff-os" if (ROOT / ".codex/srednoff-os").exists() else ROOT / "srednoff-os"
TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".py", ".sh", ".ps1", ".txt"}


def canonical_hash(path: Path) -> str:
    data = path.read_text(encoding="utf-8-sig").encode() if path.suffix in TEXT_SUFFIXES else path.read_bytes()
    return hashlib.sha256(data).hexdigest()


def upstream_lock(lock: dict, skills: Path) -> dict:
    if type(lock["schema_version"]) is not int or lock["schema_version"] != 1:
        raise ValueError("unsupported upstream lock version")
    date.fromisoformat(lock["checked_on"])
    allowed = {"ADAPT", "REFERENCE_ONLY"}
    known = {item["name"]: Path(item["path"]) for item in index(skills)}
    canonical = {"staff-debugger-agent", "test-driven-development", "principal-code-reviewer-agent",
                 "source-first-api-verifier", "pr-review-response-agent",
                 "python-async-await-patterns", "typescript-strictness-migration", "database-engineer-agent",
                 "language-specialist-agent", "property-based-testing",
                 "playwright-cli-task-workflow", "mcp-integration-builder",
                 "sql-query-plan-optimizer", "google-ads-account-audit",
                 "analytics-engineer-agent", "mcp-apps-ui-workflow"}
    identities = set()
    for item in lock["components"]:
        repo, revision, path = item["repository"], item["revision"], item["path"]
        if not (re.fullmatch(r"[\w.-]+/[\w.-]+", repo, re.ASCII)
                and all(part not in {".", ".."} for part in repo.split("/"))
                and re.fullmatch(r"[a-f0-9]{40}", revision)
                and re.fullmatch(r"[a-f0-9]{64}", item["sha256"])
                and re.fullmatch(r"[A-Za-z0-9_./-]+", path)
                and all(part not in {"", ".", ".."} for part in path.split("/"))):
            raise ValueError("invalid immutable component identity")
        key = (item["canonical_skill"], repo, revision, path)
        if key in identities:
            raise ValueError("duplicate upstream component")
        if item["canonical_skill"] not in known or item["decision"] not in allowed:
            raise ValueError("invalid canonical mapping or redistribution decision")
        if not item["license"].strip() or (item["decision"] == "ADAPT"
                                          and item["license"] not in {"MIT", "Apache-2.0 component"}):
            raise ValueError("missing or unapproved workflow adaptation license")
        identities.add(key)
    linked = set()
    for name in canonical:
        _, body = metadata(known[name] / "SKILL.md")
        for repo, revision, path in re.findall(
                r"https://github\.com/([\w.-]+/[\w.-]+)/blob/([a-f0-9]{40})/([A-Za-z0-9_./-]+)", body):
            linked.add((name, repo, revision, path))
    if not identities or identities != linked:
        raise ValueError("upstream lock differs from pinned links in canonical skill bodies")
    return {"status": "PASS", "components": len(identities),
            "scope": "offline identity/mapping validation; remote bytes not queried"}


def inventory(skills: Path, source_set: dict, checked_on: str) -> dict:
    date.fromisoformat(checked_on)
    known = {item["id"] for item in source_set["sources"]}
    rows = []
    for item in index(skills):
        folder = Path(item["path"])
        if any(path.is_symlink() for path in folder.rglob("*")):
            raise ValueError(f"symlinked skill resource: {item['name']}")
        manifest = folder / "SKILL.md"
        _, body = metadata(manifest)
        mapped = set()
        for rule in source_set["families"]:
            if re.search(rule["pattern"], item["name"]):
                mapped.update(rule["sources"])
        if not mapped.issubset(known):
            raise ValueError("unknown source ID in family mapping")
        rows.append({"name": item["name"], "content_sha256": item["content_sha256"],
                     "resources": {relative.as_posix(): (item["content_sha256"] if p == manifest else canonical_hash(p))
                                   for p, relative in resource_entries(folder)},
                     "body_chars": len(body), "description_chars": len(item["description"]),
                     "topic_sources": sorted(mapped),
                     "source_scope": "family-reference-only" if mapped else "needs-domain-review",
                     "behavioral_evidence": "not-run"})
    result = audit(skills)
    return {"schema_version": 1, "checked_on": checked_on, "skills": len(rows),
            "structural_errors": result["errors"], "findings": result["finding_counts"],
            "source_set_sha256": hashlib.sha256(json.dumps(source_set, sort_keys=True).encode()).hexdigest(),
            "records": rows,
            "claim_boundary": "All records structurally checked. Topic mapping is not semantic or model validation."}


def discovery(roots: list[Path], include_paths: bool = False) -> dict:
    entries = defaultdict(list)
    errors = []
    seen = set()
    for root_index, root in enumerate(roots):
        if not root.is_dir():
            errors.append({"root": root_index, "issue": "discovery root is not an existing directory"})
            continue
        root_resolved = root.resolve()
        for path in sorted(root.rglob("SKILL.md")):
            if not is_discovery_candidate(path, root) or "__pycache__" in path.relative_to(root).parts:
                continue
            if path.is_symlink():
                errors.append({"root": root_index, "issue": "escaping or symlinked manifest"})
                continue
            resolved = path.resolve()
            if not resolved.is_relative_to(root_resolved):
                errors.append({"root": root_index, "issue": "escaping or symlinked manifest"})
                continue
            if resolved in seen:
                continue
            seen.add(resolved)
            try:
                text = path.read_text(encoding="utf-8-sig")
                fields, _ = parse_metadata(text)
            except (ValueError, UnicodeError) as exc:
                errors.append({"root": root_index, "issue": str(exc)})
                continue
            row = {"root": root_index, "hash": hashlib.sha256(text.encode()).hexdigest(),
                   "description_chars": len(fields["description"])}
            if include_paths:
                row["path"] = str(path)
            entries[fields["name"]].append(row)
    duplicates = [{"name": name, "copies": rows, "identical": len({r["hash"] for r in rows}) == 1}
                  for name, rows in sorted(entries.items()) if len(rows) > 1]
    chars = sum(row["description_chars"] for rows in entries.values() for row in rows)
    return {"manifests": len(seen), "unique_names": len(entries), "duplicate_names": len(duplicates),
            "description_chars": chars, "duplicates": duplicates, "errors": errors,
            "claim_boundary": "Filesystem discovery candidates, not proof of host loading or exact token usage.",
            "mutations": "none"}


def upstream_drift(baseline: dict, current: dict) -> dict:
    def keyed(data):
        rows = data["sources"]
        values = {row["id"]: row for row in rows}
        if len(values) != len(rows):
            raise ValueError("duplicate source ID")
        return values
    old, new = keyed(baseline), keyed(current)
    changed = []
    for name in sorted(old.keys() & new.keys()):
        fields = [key for key in ("url", "revision", "license", "archived") if old[name].get(key) != new[name].get(key)]
        if fields:
            changed.append({"id": name, "changed_fields": fields, "action": "review-required"})
    return {"added": sorted(new.keys() - old.keys()), "removed": sorted(old.keys() - new.keys()),
            "changed": changed, "auto_install": False,
            "claim_boundary": "Compares supplied metadata; does not execute code or establish compatibility."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["inventory", "discovery", "drift", "upstream-lock"])
    parser.add_argument("--upstream-lock", type=Path, default=ROOT / "registry/UPSTREAM_SKILLS_LOCK.json")
    parser.add_argument("--skills-root", type=Path, default=SKILLS)
    parser.add_argument("--sources", type=Path, default=DATA / "maintenance-sources.json")
    parser.add_argument("--checked-on", default="2026-11-16")
    parser.add_argument("--root", type=Path, action="append", default=[])
    parser.add_argument("--include-paths", action="store_true")
    parser.add_argument("--current", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check and args.output is None:
        parser.error("--check requires --output")
    try:
        if args.action == "inventory":
            result = inventory(args.skills_root, json.loads(args.sources.read_text(encoding="utf-8-sig")), args.checked_on)
        elif args.action == "discovery":
            if not args.root:
                raise ValueError("discovery requires at least one explicit --root")
            result = discovery(args.root, args.include_paths)
        elif args.action == "upstream-lock":
            result = upstream_lock(json.loads(args.upstream_lock.read_text(encoding="utf-8")), args.skills_root)
        else:
            if not args.current:
                raise ValueError("drift requires --current")
            result = upstream_drift(json.loads(args.sources.read_text(encoding="utf-8-sig")),
                                    json.loads(args.current.read_text(encoding="utf-8-sig")))
        if args.check:
            if not args.output or not args.output.is_file() or json.loads(args.output.read_text(encoding="utf-8-sig")) != result:
                raise ValueError("maintenance evidence is stale or missing")
        elif args.output:
            save_json(args.output, result)
        else:
            print(json.dumps(result, ensure_ascii=True, indent=2))
        if result.get("structural_errors") or result.get("errors"):
            return 1
        # When stdout carries a JSON document it must remain parseable.
        if args.output:
            print(f"skill maintenance {args.action}: OK")
        return 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        print_cli_diagnostic(f"skill maintenance: FAIL: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
