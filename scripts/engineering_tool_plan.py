"""Show project-scoped validation commands without installing or executing tools."""

import argparse
import json
from pathlib import Path
import shutil


RULES = {
    "go": ("go.mod", [
        ("go", ("vet", "./..."), "static"),
        ("go", ("test", "-race", "./..."), "race-runtime"),
    ]),
    "rust": ("Cargo.toml", [
        ("cargo", ("clippy", "--locked", "--offline", "--all-targets"), "static"),
    ]),
    "python": ("pyproject.toml", [
        ("ruff", ("check", "."), "static"),
    ]),
    "openapi": ("", [
        ("oasdiff", ("breaking", "<baseline>", "<candidate>"), "compatibility"),
    ]),
}


def plan(project, language, which=shutil.which):
    if language == "go" and (project / "go.work").is_file():
        return {"status": "PLAN_ONLY", "manifest": "go.work",
                "tools": [{"kind": "workspace-discovery", "available": bool(which("go")),
                           "argv": ["go", "work", "edit", "-json"], "status": "NOT_RUN"}],
                "note": "Run from the workspace root; review the member paths, then run `go vet ./...` "
                        "and `go test -race ./...` in each relevant module directory. The root's `./...` "
                        "alone does not cover every workspace module."}
    manifest, specs = RULES[language]
    if manifest and not (project / manifest).is_file():
        return {"status": "NOT_APPLICABLE", "manifest": manifest, "tools": []}
    return {"status": "PLAN_ONLY", "manifest": manifest or None,
            "tools": [{"kind": kind, "available": bool(which(exe)), "argv": [exe, *args],
                       "status": "NOT_RUN"} for exe, args, kind in specs]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path("."))
    parser.add_argument("--language", choices=RULES, required=True)
    args = parser.parse_args()
    if not args.project.is_dir():
        parser.error("project directory does not exist")
    print(json.dumps(plan(args.project, args.language), indent=2))


if __name__ == "__main__":
    main()
