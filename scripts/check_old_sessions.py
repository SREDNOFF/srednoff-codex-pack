"""Bound the optional historical project check, even on a blocked filesystem."""
from pathlib import Path
import os
import stat
import subprocess
import sys


def scan(root):
    pending = [Path(root)]
    total = missing = unreadable = 0
    while pending:
        parent = pending.pop()
        try:
            with os.scandir(parent) as entries:
                for entry in entries:
                    name = entry.name.lower()
                    if (name in {".git", "node_modules", "codex-benchmark-runs", ".tmp"}
                            or ".bak." in name or (name == "cache" and parent.name.lower() == "plugins")):
                        continue
                    if entry.is_symlink():
                        continue
                    if os.name == "nt" and entry.stat(follow_symlinks=False).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(Path(entry.path))
                    elif name == "agents.md" and entry.is_file(follow_symlinks=False):
                        with open(entry.path, encoding="utf-8-sig") as file:
                            text = file.read(1_048_577)
                        if len(text) > 1_048_576:
                            unreadable += 1
                            continue
                        total += 1
                        missing += "srednoff os startup notification rule" not in text.lower()
        except (OSError, UnicodeError):
            unreadable += 1
    print(f"agents_files={total}; missing_srednoff={missing}; incomplete={unreadable}")
    return int(bool(missing or unreadable))


def bounded(root, seconds):
    try:
        return subprocess.run([sys.executable, __file__, root, "--scan"],
                              timeout=seconds, check=False).returncode
    except subprocess.TimeoutExpired:
        print(f"old-sessions timeout after {seconds}s; incomplete")
        return 1


if __name__ == "__main__":
    path, mode = sys.argv[1:]
    sys.exit(scan(path) if mode == "--scan" else bounded(path, int(mode)))
