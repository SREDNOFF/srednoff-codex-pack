"""Add missing public template files to a project without replacing existing files."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil

from skill_catalog import DISCOVERY_ANCHORS, index
from update_installed_library import ROOTS, equivalent, validate_planned_manifests

INSTRUCTIONS = {Path("AGENTS.md"), Path("code_review.md")}
GENERATED = (".codex/skill-index.json", ".agent/skill-profile.json",
             ".agent/skill-deployment.json", ".codex/srednoff-os/discovery-profile.json")


def project_path(project: Path, relative: Path, directory: bool = False) -> Path:
    target = project / relative
    if not target.resolve().is_relative_to(project):
        raise ValueError(f"project path escapes root: {relative.as_posix()}")
    for parent in target.parents:
        if parent == project:
            break
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise ValueError(f"project parent is not an ordinary directory: {relative.as_posix()}")
    if target.is_symlink() or (target.exists() and not (target.is_dir() if directory else target.is_file())):
        raise ValueError(f"project path has incompatible type: {relative.as_posix()}")
    return target


def init_files(package: Path, project: Path, apply: bool = False, legacy_discovery: bool = False) -> dict:
    package, project = package.resolve(), project.resolve()
    if package.is_relative_to(project) or project.is_relative_to(package):
        raise ValueError("project and public template must be separate")
    if not (package / ".srednoff-package.json").is_file() or not project.is_dir():
        raise ValueError("complete public template and existing project directory required")

    manifest = json.loads((package / ".srednoff-package.json").read_text(encoding="utf-8-sig"))
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1 or manifest.get("kind") != "srednoff-os-distribution":
        raise ValueError("invalid public distribution manifest")

    generated = [project_path(project, Path(name)) for name in GENERATED]
    native = project_path(project, Path(".agents/skills"), directory=True)
    marker = generated[-1]
    compact = False
    if marker.is_file():
        state = json.loads(marker.read_text(encoding="utf-8-sig"))
        if not isinstance(state, dict) or state.get("schema_version") != 1:
            raise ValueError("unrecognized discovery marker; inspect existing installation")
        mode = state.get("mode")
        if mode not in {"legacy", "compact"}:
            raise ValueError("unrecognized discovery mode; inspect existing installation")
        compact = mode == "compact"
    files = [package / relative for relative in INSTRUCTIONS]
    for root in ROOTS:
        folder = package / root
        if not folder.is_dir():
            raise ValueError(f"public template missing directory: {root}")
        files.extend(p for p in folder.rglob("*") if p.is_file())
    operations, conflicts, preserved = [], [], []
    skipped = 0
    for source in sorted(set(files)):
        relative = source.relative_to(package)
        if any(".bak." in p or p == "__pycache__" for p in relative.parts) or source.suffix in {".pyc", ".log"}:
            continue
        if source.is_symlink() or not source.is_file() or not source.resolve().is_relative_to(package):
            raise ValueError(f"template source is not an ordinary file: {relative.as_posix()}")
        destinations = [relative]
        parts = relative.parts
        if compact and parts[:2] == (".codex", "skills"):
            destinations = [Path(".codex/srednoff-os/library", *parts[2:])]
            if parts[2] in DISCOVERY_ANCHORS:
                destinations.append(relative)
        for candidate in destinations:
            target = project_path(project, candidate)
            if equivalent(source, target):
                skipped += 1
            elif target.exists():
                if relative in INSTRUCTIONS:
                    preserved.append(candidate.as_posix())
                else:
                    conflicts.append(candidate.as_posix())
            else:
                operations.append((source, target))

    if conflicts:
        raise ValueError("existing files differ; no template files copied. Use a reviewed upgrade: "
                         + ", ".join(sorted(conflicts)[:8]))
    repeat = any(p.exists() for p in generated)
    if repeat and operations:
        raise ValueError("existing generated project state; no template files copied. Use the reviewed updater.")
    if repeat:
        if not generated[0].is_file() or (not marker.is_file() and not legacy_discovery):
            raise ValueError("existing generated project state is incomplete or discovery mode is unconfirmed; inspect it or use the reviewed updater")
        expected = index(project / ".codex/skills", project)
        try:
            actual = json.loads(generated[0].read_text(encoding="utf-8-sig"))
        except (ValueError, OSError) as exc:
            raise ValueError("existing project index is unreadable; inspect it before updating") from exc
        if actual != expected:
            raise ValueError("existing project index differs from discovered skills; inspect it before updating")

    else:
        # The wrappers build the catalog immediately after this copy. Validate
        # the projected library first, including existing private workflows.
        validate_planned_manifests(project / ".codex/skills", operations)

    if apply and not repeat:
        for source, target in operations:
            target.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive creation guards against overwriting a file created after planning.
            with source.open("rb") as reader, target.open("xb") as writer:
                shutil.copyfileobj(reader, writer)
            shutil.copymode(source, target)
            if os.name != "nt" and target.name in {"init-codex-project.sh", "install-codex-md-os.sh"}:
                target.chmod(target.stat().st_mode | 0o111)
    return {"created": len(operations), "skipped": skipped, "preserved": sorted(preserved),
            "repeat": repeat, "native_preexisting": native.exists()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--legacy-discovery", action="store_true")
    args = parser.parse_args()
    try:
        result = init_files(args.package, args.project, args.apply, args.legacy_discovery)
        for relative in result["preserved"]:
            print(f"preserved existing project instructions: {relative}")
        if "AGENTS.md" in result["preserved"]:
            print("Existing AGENTS.md kept; review the template and merge only desired instructions manually.")
        if result["repeat"]:
            print("Existing project index verified; no files changed. Verify status separately; use the reviewed updater or explicit profile command for changes.")
            return 10
        label = "created" if args.apply else "would create"
        print(f"{label}: {result['created']}; skipped unchanged: {result['skipped']}")
        return 0
    except (ValueError, OSError) as exc:
        print(f"project initialization failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
