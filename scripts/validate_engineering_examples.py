"""Run the shipped, local engineering examples without installing toolchains."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


def go_test_evidence(output, expected):
    """Require every named test/seed to run and terminate, not just package exit zero."""
    expected = set(expected)
    started, completed, skipped = set(), set(), set()
    package = None
    package_pass = False
    try:
        for line in output.splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            if not isinstance(event, dict) or not isinstance(event.get("Action"), str):
                raise ValueError
            action = event["Action"]
            if action not in ("run", "pass", "skip", "fail"):
                continue
            current_package, test = event.get("Package"), event.get("Test", "")
            if (not isinstance(current_package, str) or not current_package or
                    not isinstance(test, str) or action == "fail" or package_pass):
                raise ValueError
            if package is None:
                package = current_package
            if current_package != package:
                raise ValueError
            if not test:
                if action != "pass" or completed != expected:
                    raise ValueError
                package_pass = True
            elif action == "run":
                if test not in expected or test in started:
                    raise ValueError
                started.add(test)
            else:
                if test not in started or test in completed:
                    raise ValueError
                completed.add(test)
                if action == "skip":
                    skipped.add(test)
        if started != expected or completed != expected or not package_pass:
            raise ValueError
    except (ValueError, TypeError):
        return {"status": "FAIL", "reason": "missing or inconsistent Go JSON execution evidence"}
    evidence = {"reported_tests": len(completed)}
    if skipped:
        evidence.update(status="BLOCKED", reason="Go reported skipped tests/seeds")
    else:
        evidence.update(status="PASS", observed_passes=len(completed))
    return evidence


def rust_test_evidence(output, expected):
    running = re.findall(r"^running (\d+) tests?[ \t]*$", output, re.MULTILINE)
    results = re.findall(r"^test ([^\r\n]+?) \.\.\. (ok|FAILED|ignored(?:, [^\r\n]+)?)[ \t]*$", output, re.MULTILINE)
    summaries = re.findall(r"^test result: (ok|FAILED)\. (\d+) passed; (\d+) failed; (\d+) ignored; "
                           r"(\d+) measured; (\d+) filtered out(?:; finished in [0-9.]+s)?;?[ \t]*$", output, re.MULTILINE)
    invalid = {"status": "FAIL", "reason": "missing or inconsistent Rust libtest execution evidence"}
    if running != ["1"] or len(results) != 1 or results[0][0] != expected or len(summaries) != 1:
        return invalid
    status, *raw_counts = summaries[0]
    passed, failed, ignored, measured, filtered = map(int, raw_counts)
    result = results[0][1]
    if status != "ok" or failed or measured or filtered or passed + ignored != 1:
        return invalid
    if result.startswith("ignored") and ignored == 1:
        return {"status": "BLOCKED", "reported_tests": 1, "reason": "Rust reported an ignored test"}
    if result == "ok" and passed == 1:
        return {"status": "PASS", "reported_tests": 1, "observed_passes": 1}
    return invalid


def run_examples(package, seconds, go=None, typescript_js=None):
    findings = {}
    roots = (package / ".codex/skills", package / ".codex/srednoff-os/library",
             package / "skills", package / "srednoff-os/library")

    def fixture(skill, filename):
        for root in roots:
            path = root / skill / "references" / filename
            if path.is_file():
                return str(path)
        raise ValueError(f"missing packaged example: {skill}/{filename}")

    def blocked(name, reason):
        findings[name] = {"status": "BLOCKED", "reason": reason}

    def check(name, command, scratch, env=None, *, expected_tests=None, expected_tap_tests=None, expected_go_tests=None, expected_rust_test=None, expected_cpp_marker=None):
        try:
            result = subprocess.run(command, cwd=scratch, env=env, timeout=seconds,
                                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace")
            findings[name] = {"status": "PASS" if result.returncode == 0 else "FAIL",
                              "exit_code": result.returncode}
            if result.returncode:
                findings[name]["diagnostic"] = (result.stderr or result.stdout).strip()[-1200:]
            elif expected_tests is not None:
                # unittest can exit zero after skipping every selected test.
                # Require the exact selected class count and an unqualified OK.
                output = result.stdout + "\n" + result.stderr
                counts = re.findall(r"^Ran (\d+) tests? in [0-9.]+s\s*$", output, re.MULTILINE)
                summaries = re.findall(r"^OK(?: \(([^)]+)\))?\s*$", output, re.MULTILINE)
                findings[name]["expected_tests"] = expected_tests
                if len(counts) != 1 or int(counts[0]) != expected_tests or len(summaries) != 1:
                    findings[name].update(status="FAIL", reason="unexpected unittest test count or summary")
                else:
                    findings[name]["reported_tests"] = int(counts[0])
                    if summaries[0]:
                        findings[name].update(status="BLOCKED", reason=f"unittest reported {summaries[0]}")
                    else:
                        findings[name]["observed_passes"] = expected_tests
            elif expected_tap_tests is not None:
                # A zero exit from node:test is not proof that the fixtures ran.
                fields = ("tests", "pass", "fail", "cancelled", "skipped", "todo")
                counts = {field: re.findall(rf"^# {field} (\d+)\s*$", result.stdout, re.MULTILINE)
                          for field in fields}
                findings[name]["expected_tests"] = expected_tap_tests
                if any(len(values) != 1 for values in counts.values()):
                    findings[name].update(status="FAIL", reason="missing or duplicate TAP summary")
                else:
                    totals = {field: int(values[0]) for field, values in counts.items()}
                    findings[name]["reported_tests"] = totals["tests"]
                    if (totals["tests"] != expected_tap_tests or totals["fail"] or totals["cancelled"] or
                            sum(totals[field] for field in fields[1:]) != totals["tests"]):
                        findings[name].update(status="FAIL", reason="unexpected TAP test count or failed/cancelled tests")
                    elif totals["skipped"] or totals["todo"]:
                        findings[name].update(status="BLOCKED", reason="TAP reported skipped/todo tests")
                    else:
                        findings[name]["observed_passes"] = totals["pass"]
            elif expected_go_tests is not None:
                findings[name]["expected_tests"] = len(expected_go_tests)
                findings[name].update(go_test_evidence(result.stdout, expected_go_tests))
            elif expected_rust_test is not None:
                findings[name]["expected_tests"] = 1
                findings[name].update(rust_test_evidence(result.stdout, expected_rust_test))
            elif expected_cpp_marker is not None:
                if result.stdout.strip() != expected_cpp_marker:
                    findings[name].update(status="FAIL", reason="missing or inconsistent C++ fixture completion evidence")
                else:
                    findings[name]["fixture_completion"] = "PASS"
            return findings[name]["status"] == "PASS"
        except (OSError, subprocess.TimeoutExpired) as exc:
            findings[name] = {"status": "FAIL", "reason": type(exc).__name__}
            return False

    debugger = "staff-debugger-agent"
    property_skill = "property-based-testing"
    specialist = "language-specialist-agent"
    node = shutil.which("node")
    explicit_go = go is not None
    go = go or shutil.which("go")
    rustc = shutil.which("rustc")
    clang = shutil.which("clang++")
    tsc = shutil.which("tsc")
    with TemporaryDirectory(prefix="srednoff-examples-") as scratch:
        if sys.version_info >= (3, 11):
            check("python", [sys.executable, "-B", fixture("python-async-await-patterns", "test_asyncio_ownership.py"),
                             "TaskGroupOwnershipTest"], scratch, expected_tests=1)
        else:
            blocked("python", "Python 3.11+ required for TaskGroup")
        if sys.version_info >= (3, 13):
            check("python-queue-shutdown", [sys.executable, "-B", fixture("python-async-await-patterns", "test_asyncio_ownership.py"),
                                            "QueueShutdownTests"], scratch, expected_tests=2)
        else:
            blocked("python-queue-shutdown", "Python 3.13+ required for Queue.shutdown")
        ts_sample = fixture("typescript-strictness-migration", "api_type_contract.ts")
        version = ()
        if node:
            try:
                raw = subprocess.check_output([node, "--version"], cwd=scratch, timeout=min(10, seconds),
                                              text=True, stdin=subprocess.DEVNULL)
                match = re.fullmatch(r"v(\d+)\.(\d+)\.\d+", raw.strip())
                version = tuple(map(int, match.groups())) if match else ()
            except (OSError, subprocess.SubprocessError):
                pass
        if version >= (18, 15):
            check("node", [node, "--test", "--test-reporter=tap", fixture(debugger, "node-flush-snapshot.test.mjs"),
                           fixture(property_skill, "stateful-queue.test.mjs")], scratch, expected_tap_tests=2)
        else:
            blocked("node", "Node.js 18.15+ with TAP test reporter required")
        if version >= (22, 6):
            check("typescript-runtime", [node, "--experimental-strip-types", ts_sample], scratch)
        else:
            blocked("typescript-runtime", "Node.js 22.6+ required for TypeScript type stripping")
        explicit_typescript = typescript_js is not None
        if explicit_typescript:
            # Never silently replace the requested local compiler with PATH tsc.
            compiler = [node, typescript_js] if node and version else None
        else:
            compiler = [tsc] if tsc else None
        typescript_version = ()
        if compiler:
            try:
                raw = subprocess.check_output([*compiler, "--version"], cwd=scratch,
                                              timeout=min(10, seconds), text=True, encoding="utf-8", errors="replace",
                                              stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                match = re.fullmatch(r"Version (\d+)\.(\d+)\.\d+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?(?:\+[0-9A-Za-z.-]+)?", raw.strip())
                typescript_version = tuple(map(int, match.groups())) if match else ()
            except (OSError, subprocess.SubprocessError):
                pass
        if typescript_version >= (5, 4):
            flags = ["--strict", "--noEmit", "--pretty", "false", "--target", "ES2022",
                     "--noUncheckedIndexedAccess", "--exactOptionalPropertyTypes"]
            negative = Path(scratch) / "typecheck-negative.ts"
            negative.write_text('const invalid: number = "not a number";\n', encoding="utf-8")
            # A wrapper reporting a version and returning zero for every file
            # still cannot prove type checking. Require a real diagnostic on a
            # disposable invalid control before accepting the positive fixture.
            try:
                result = subprocess.run([*compiler, *flags, str(negative)], cwd=scratch, timeout=seconds,
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                        encoding="utf-8", errors="replace")
                output = result.stdout + "\n" + result.stderr
                if result.returncode in (1, 2) and re.search(r"^.*typecheck-negative\.ts\(\d+,\d+\): error TS2322:", output, re.MULTILINE):
                    check("typescript-compiler", [*compiler, *flags, ts_sample], scratch)
                    findings["typescript-compiler"]["negative_control"] = "PASS"
                else:
                    findings["typescript-compiler"] = {"status": "FAIL", "negative_control": "FAIL",
                                                       "reason": "invalid type control did not report TS2322",
                                                       "exit_code": result.returncode, "diagnostic": output.strip()[-1200:]}
            except (OSError, subprocess.TimeoutExpired) as exc:
                findings["typescript-compiler"] = {"status": "FAIL", "negative_control": "FAIL", "reason": type(exc).__name__}
        else:
            reason = "TypeScript 5.4+ compiler not verified" if compiler else "TypeScript compiler not found"
            if explicit_typescript:
                if compiler is None:
                    reason = "explicit TypeScript compiler path requires verified Node.js"
                else:
                    reason += " at explicit tool path"
                findings["typescript-compiler"] = {"status": "FAIL", "reason": reason}
            else:
                blocked("typescript-compiler", reason)
        go_version = ()
        env = dict(os.environ, GOTOOLCHAIN="local", GOPROXY="off", GOSUMDB="off", GOENV="off")
        if go:
            # Some platforms expose an unrelated executable named go. Verify
            # the tool identity/version before treating its test exit as evidence.
            try:
                raw = subprocess.check_output([go, "version"], cwd=scratch, env=env,
                                              timeout=min(10, seconds), text=True, encoding="utf-8", errors="replace",
                                              stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                match = re.fullmatch(r"go version go(\d+)\.(\d+)(?:\.\d+)?(?:rc\d+|beta\d+)?(?: X:[^\s]+)? \S+/\S+", raw.strip())
                go_version = tuple(map(int, match.groups())) if match else ()
            except (OSError, subprocess.SubprocessError):
                pass
        if go_version >= (1, 18):
            check("go", [go, "test", "-json", "-count=1", fixture(debugger, "go_lifecycle_test.go")], scratch, env,
                  expected_go_tests=("TestCanceledSendPreservesCause",))
            check("go-fuzz-seeds", [go, "test", "-json", "-count=1", fixture(property_skill, "line_endings_fuzz_test.go")],
                  scratch, env, expected_go_tests=("FuzzCountCRLF", *(f"FuzzCountCRLF/seed#{i}" for i in range(5))))
        else:
            reason = "Go 1.18+ compiler not verified" if go else "Go compiler not found"
            for name in ("go", "go-fuzz-seeds"):
                if explicit_go:
                    findings[name] = {"status": "FAIL", "reason": reason + " at explicit tool path"}
                else:
                    blocked(name, reason)
        suffix = ".exe" if os.name == "nt" else ""
        if rustc:
            binary = str(Path(scratch) / ("ownership" + suffix))
            if check("rust-compile", [rustc, "--test", fixture(debugger, "rust_ownership.rs"), "-o", binary], scratch):
                check("rust", [binary, "--format", "pretty"], scratch,
                      expected_rust_test="borrow_or_move_depends_on_the_work_lifetime")
            else:
                blocked("rust", "Rust compilation failed")
        else:
            blocked("rust-compile", "rustc not found")
            blocked("rust", "rustc not found")
        if clang:
            binary = str(Path(scratch) / ("projection" + suffix))
            if check("cpp-compile", [clang, "-std=c++17", fixture(specialist, "owned_projection.cpp"),
                                     "-o", binary], scratch):
                check("cpp", [binary], scratch, expected_cpp_marker="owned projection checks passed")
            else:
                blocked("cpp", "C++ compilation failed")
        else:
            blocked("cpp-compile", "compatible clang++ and linker not found")
            blocked("cpp", "compatible clang++ and linker not found")
        blocked("kotlin", "requires a configured JVM test project with kotlin-test and kotlinx-coroutines-test")
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--go", type=Path, help="Explicit local Go executable")
    parser.add_argument("--typescript-js", type=Path, help="Explicit local TypeScript tsc.js")
    parser.add_argument("--timeout", type=int, default=90)
    args = parser.parse_args()
    if not 1 <= args.timeout <= 180:
        parser.error("timeout must be between 1 and 180 seconds")
    for binary in (args.go, args.typescript_js):
        if binary is not None and not binary.is_file():
            parser.error("explicit tool path must be an existing file")
    try:
        checks = run_examples(ROOT, args.timeout, str(args.go.resolve()) if args.go else None,
                              str(args.typescript_js.resolve()) if args.typescript_js else None)
    except ValueError as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc)}))
        return 1
    failed = any(check["status"] == "FAIL" for check in checks.values())
    status = "FAIL" if failed else "PARTIAL" if any(x["status"] == "BLOCKED" for x in checks.values()) else "PASS"
    print(json.dumps({"status": status, "checks": checks}, indent=2))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
