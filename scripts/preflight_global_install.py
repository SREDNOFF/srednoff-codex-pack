"""Validate a fresh global installation before any managed files are copied."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

from init_project_files import project_path
from update_installed_library import ROOTS, validate_planned_manifests


def preflight(package: Path, home: Path) -> None:
    package, home = package.resolve(), home.resolve()
    if package.is_relative_to(home) or home.is_relative_to(package):
        raise ValueError("installation home and public package must be separate")
    if home.exists() and not home.is_dir():
        raise ValueError("installation home is not a directory")
    template = Path("templates/codex-md-os")
    # These personal files retain the installers' documented special handling.
    for relative in (Path("AGENTS.md"), Path("code_review.md"), Path("skill-index.json")):
        project_path(home, relative)
    # A passive library belongs to a managed discovery profile; without its
    # marker an existing nonempty library might contain interrupted or private
    # state. Refuse before copying (including legacy installs); an empty
    # directory alone is harmless.
    library = project_path(home, Path("srednoff-os/library"), directory=True)
    if library.is_dir() and any(library.iterdir()):
        raise ValueError("unrecognized passive state in srednoff-os/library; no installation files copied. Review and resolve before installing.")
    files = [package / name for name in ("AGENTS.md", "code_review.md", ".srednoff-package.json", ".codex/skill-index.json")]
    for root in ROOTS:
        folder = package / root
        if not folder.is_dir():
            raise ValueError(f"public package missing directory: {root}")
        files.append(folder)
        files.extend(folder.rglob("*"))
    conflicts = []
    planned = []
    for source in sorted(set(files)):
        relative = source.relative_to(package)
        if source.is_symlink() or not source.resolve().is_relative_to(package) or not (source.is_file() or source.is_dir()):
            raise ValueError(f"public package path is not an ordinary file or directory: {relative.as_posix()}")
        targets = [template / relative]
        if relative.parts[:2] in ((".codex", "skills"), (".codex", "srednoff-os")):
            targets.append(Path(*relative.parts[1:]))
        elif relative.parts[0] not in {"AGENTS.md", "code_review.md", ".agent", ".codex", ".srednoff-package.json"}:
            targets.append(relative)
        for destination in targets:
            target = project_path(home, destination, directory=source.is_dir())
            if source.is_file() and target.is_file() and source.read_bytes() != target.read_bytes():
                conflicts.append(destination.as_posix())
            if source.is_file():
                planned.append((source, target))
    if conflicts:
        raise ValueError("existing files differ; no installation files copied. Review and resolve conflicts: "
                         + ", ".join(sorted(conflicts)[:8]))
    validate_planned_manifests(home / "skills", planned)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--home", type=Path, required=True)
    args = parser.parse_args()
    try:
        preflight(args.package, args.home)
    except (ValueError, OSError) as exc:
        print(f"global installation preflight failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
