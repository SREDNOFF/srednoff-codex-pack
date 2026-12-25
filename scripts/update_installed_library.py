"""Refresh an existing library against a known prior package, preserving local edits."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

from skill_catalog import DISCOVERY_ANCHORS, index, metadata, save_json

ROOTS = (".agent", ".codex/skills", ".codex/srednoff-os", "scripts", "evals",
         "profiles", "policies", "registry", "integrations", "bundles", "agents", "docs")


def equivalent(first: Path, second: Path) -> bool:
    if not first.is_file() or not second.is_file():
        return False
    if first.suffix in {".md", ".ps1", ".sh", ".py", ".json", ".yaml", ".yml", ".txt"}:
        try:
            return first.read_text(encoding="utf-8-sig") == second.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            # Unknown or legacy local encodings are equal only byte-for-byte.
            # Do not let a customized Windows text file abort the whole update.
            return first.read_bytes() == second.read_bytes()
    return first.read_bytes() == second.read_bytes()


def discovery_mode(marker: Path) -> str:
    """Use legacy layout only for absent or explicitly legacy markers."""
    if not marker.exists() and not marker.is_symlink():
        return "legacy"
    if not marker.is_file():
        raise ValueError("unrecognized discovery marker; inspect existing installation")
    state = json.loads(marker.read_text(encoding="utf-8-sig"))
    if not isinstance(state, dict):
        raise ValueError("unrecognized discovery marker; inspect existing installation")
    # Keep previously accepted mode-only markers compatible, but never accept
    # an explicitly unknown version (including JSON booleans).
    version = state.get("schema_version", 1)
    if type(version) is not int or version != 1:
        raise ValueError("unrecognized discovery marker; inspect existing installation")
    mode = state.get("mode")
    if mode not in ("legacy", "compact"):
        raise ValueError("unrecognized discovery mode; inspect existing installation")
    return mode


def destinations(relative: Path, home: Path, project: bool = False):
    if project:
        marker = home / ".codex/srednoff-os/discovery-profile.json"
        compact_mode = discovery_mode(marker) == "compact"
        parts = relative.parts
        if compact_mode and parts[:2] == (".codex", "skills"):
            # The inventory covers the entire passive library, including anchors.
            yield home / ".codex/srednoff-os/library" / Path(*parts[2:])
            if parts[2] not in DISCOVERY_ANCHORS:
                return
        yield home / relative
        return
    yield home / "templates/codex-md-os" / relative
    if relative == Path(".srednoff-package.json"):
        return
    parts = relative.parts
    if parts[:2] == (".codex", "skills"):
        marker = home / "srednoff-os/discovery-profile.json"
        compact_mode = discovery_mode(marker) == "compact"
        if compact_mode:
            yield home / "srednoff-os/library" / Path(*parts[2:])
        if not compact_mode or parts[2] in DISCOVERY_ANCHORS:
            yield home / "skills" / Path(*parts[2:])
    elif parts[:2] == (".codex", "srednoff-os"):
        yield home / "srednoff-os" / Path(*parts[2:])
    elif parts[0] not in {"AGENTS.md", "code_review.md", ".agent", ".codex"}:
        yield home / relative


def validate_planned_manifests(root: Path, operations: list[tuple[Path, Path]]) -> None:
    """Check the manifests that the existing index builder will see after copying.

    Use planned replacement sources instead of rejecting an old manifest that
    the update will legitimately repair. Do not copy private files to staging.
    """
    planned = {target: source for source, target in operations}

    def names(directory: Path, overrides: set[str]) -> set[str]:
        candidates = set(directory.rglob("SKILL.md"))
        candidates.update(path for path in planned if path.name == "SKILL.md" and
                          path.is_relative_to(directory))
        found = set()
        for path in sorted(candidates):
            if ".system" in path.parts or any(".bak." in part for part in path.parts):
                continue
            try:
                name = metadata(planned.get(path, path))[0]["name"]
            except (ValueError, OSError) as exc:
                raise ValueError(f"catalog preflight failed for {path.relative_to(root.parent).as_posix()}: {exc}") from exc
            if name in overrides:
                continue  # Active skills intentionally override passive copies.
            if name in found:
                raise ValueError(f"catalog preflight failed: duplicate skill name: {name}")
            found.add(name)
        return found

    active = names(root, set())
    marker = root.parent / "srednoff-os/discovery-profile.json"
    marker_source = planned.get(marker, marker)
    passive = set()
    if discovery_mode(marker_source) == "compact":
        library = marker.parent / "library"
        if library.is_symlink() or not library.resolve().is_relative_to(root.parent.resolve()):
            raise ValueError("catalog preflight failed: passive library escapes installation metadata")
        # A missing library can be restored by planned package files.
        if not library.is_dir() and not any(path.is_relative_to(library) for path in planned):
            raise ValueError("catalog preflight failed: compact discovery marker has no passive library")
        passive = names(library, active)
    if not active and not passive:
        raise ValueError("catalog preflight failed: empty skill catalog")


def validate_file_destination(path: Path, home: Path, label: str) -> None:
    for parent in path.parents:
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise ValueError(f"{label} parent is not an ordinary directory: {path.relative_to(home).as_posix()}")
        if parent == home:
            break
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"{label} is not an ordinary file: {path.relative_to(home).as_posix()}")


def update(package: Path, previous: Path, home: Path, apply: bool = False, project: bool = False) -> dict:
    package, previous, home = package.resolve(), previous.resolve(), home.resolve()
    for root in (package, previous):
        if not (root / "AGENTS.md").is_file() or not (root / ".codex/skills").is_dir():
            raise ValueError("current and previous packages must be complete public packages")
    if home == package or home == previous or home.is_relative_to(package) or home.is_relative_to(previous):
        raise ValueError("installation home must be separate from package sources")
    index_path = home / ".codex/skill-index.json" if project else home / "skill-index.json"
    validate_file_destination(index_path, home, "index destination")
    if not index_path.resolve().is_relative_to(home):
        raise ValueError("index destination escapes installation home")
    files = [package / "AGENTS.md", package / "code_review.md", package / ".codex/skill-index.json"]
    if not project:
        files.append(package / ".srednoff-package.json")
    for root in ROOTS:
        files.extend(path for path in (package / root).rglob("*") if path.is_file())
    operations, conflicts = [], []
    for source in sorted(set(files)):
        if not source.exists():
            continue
        relative = source.relative_to(package)
        if any(".bak." in part or part == "__pycache__" for part in relative.parts) or source.suffix in {".pyc", ".log"}:
            continue
        if source.is_symlink() or not source.resolve().is_relative_to(package):
            raise ValueError("source symlinks are not deployable")
        if project and relative == Path(".codex/skill-index.json"):
            continue  # Regenerated against preserved project overrides below.
        for target in destinations(relative, home, project):
            if not target.resolve().is_relative_to(home):
                raise ValueError("destination escapes installation home")
            if equivalent(source, target):
                continue
            if target.exists() and not equivalent(target, previous / relative):
                conflicts.append(target.relative_to(home).as_posix())
                continue
            validate_file_destination(target, home, "update destination")
            operations.append((source, target))
    root = home / ".codex/skills" if project else home / "skills"
    validate_planned_manifests(root, operations)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = home / (".agent/backups" if project else "backups") / f"srednoff-update-{stamp}"
    if not backup.resolve().is_relative_to(home):
        raise ValueError("backup destination escapes installation root")
    for _, target in operations:
        if target.exists():
            validate_file_destination(backup / target.relative_to(home), home, "backup destination")
    if operations and index_path.is_file():
        # A rebuilt index may also need a backup after copying. Validate its
        # destination up front, before any earlier operation can write.
        validate_file_destination(backup / index_path.relative_to(home), home, "backup destination")
    index_rebuilt = False
    if apply:
        for source, target in operations:
            if target.exists():
                saved = backup / target.relative_to(home)
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, saved)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        rows = index(root, home if project else None)
        next_index = (json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        if not index_path.is_file() or index_path.read_bytes() != next_index:
            if index_path.is_file():
                saved = backup / index_path.relative_to(home)
                validate_file_destination(saved, home, "backup destination")
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(index_path, saved)
            save_json(index_path, rows)
            index_rebuilt = True
    return {"applied": apply, "changed_files": len(operations), "preserved_conflicts": conflicts,
            "personal_agents_preserved": True, "backup": str(backup) if apply else None,
            "index_rebuilt": index_rebuilt}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--previous-package", type=Path, required=True)
    parser.add_argument("--home", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--project-installation", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(update(args.package, args.previous_package, args.home, args.apply, args.project_installation), indent=2))
        return 0
    except (ValueError, OSError) as exc:
        print(f"installation update failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
