"""python check_binding.py < fixture.json

Supply one tool from tools/list, resources from resources/list and contents
from resources/read as {"tool": {...}, "resources": [...], "contents": [...]}.
Check URI identity only. Never fetch, render or print untrusted content.
"""
import json
import sys


def bound(fixture):
    try:
        uri = fixture["tool"]["_meta"]["ui"]["resourceUri"]
        if not isinstance(uri, str) or not uri.startswith("ui://") or not uri[5:].strip():
            return False
        return all(isinstance(items, list) and sum(item["uri"] == uri for item in items) == 1
                   for items in (fixture["resources"], fixture["contents"]))
    except (TypeError, KeyError):
        return False


if __name__ == "__main__":
    try:
        ok = bound(json.load(sys.stdin))
    except ValueError:
        ok = False
    print("static URI matched" if ok else "unverified binding: use text fallback")
    sys.exit(0 if ok else 1)
