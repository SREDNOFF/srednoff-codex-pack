"""Offline only: python periods.py < fixture.json

Synthetic input (dates in the confirmed client's local time):
{"clients":["A","B"],"target":"B","today":"2026-03-16","start":"2026-03-09","end":"2026-03-15"}
clients must be the confirmed non-manager allowlist, not the login accounts.
"""
from datetime import date, timedelta
import json
import sys


def plan(fixture):
    clients, target = fixture.get("clients"), fixture.get("target")
    if (not isinstance(clients, list) or not isinstance(target, str)
            or not target.strip() or clients.count(target) != 1):
        raise ValueError("one explicit in-scope client required")
    start, end, today = (date.fromisoformat(fixture[k]) for k in ("start", "end", "today"))
    if not start <= end < today:
        raise ValueError("expected closed calendar days in client time")
    span = end - start + timedelta(days=1)
    result = {"target": target, "days": span.days, "weekday_aligned": span.days % 7 == 0}
    for label, offset in (("current", timedelta()), ("prior", span)):
        clause = (f" FROM campaign WHERE segments.date BETWEEN '{start - offset}'"
                  f" AND '{end - offset}'")
        result[label] = {
            "traffic": "SELECT campaign.id, metrics.clicks, metrics.cost_micros, metrics.conversions" + clause,
            "actions": "SELECT campaign.id, segments.conversion_action, metrics.conversions" + clause,
        }
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(plan(json.load(sys.stdin)), indent=2))
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        sys.exit("Invalid offline account or reporting window; see periods.py input contract.")
