"""Count potential retry groups in synthetic, single-project PostHog fixtures.

python event_replay.py < events.json
Input: JSON array of {uuid, event, distinct_id, timestamp} with timezone.
No network, raw identities, or estimates of server-side ingestion.
"""
from collections import Counter
from datetime import datetime, timezone
import json
import sys
from uuid import UUID


def summarize(rows):
    if not isinstance(rows, list):
        raise ValueError("expected an event array")
    groups = Counter()
    for row in rows:
        if not isinstance(row, dict) or not all(
            isinstance(row.get(key), str) and row[key].strip()
            for key in ("uuid", "event", "distinct_id", "timestamp")
        ):
            raise ValueError("incomplete fixture")
        raw = row["timestamp"]
        stamp = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw)
        if stamp.tzinfo is None:
            raise ValueError("timezone required")
        day = stamp.astimezone(timezone.utc).date()
        groups[UUID(row["uuid"]), row["event"], row["distinct_id"], day] += 1
    return {"attempts": len(rows), "candidate_groups": len(groups),
            "repeated_attempts": len(rows) - len(groups)}


if __name__ == "__main__":
    try:
        print(json.dumps(summarize(json.load(sys.stdin))))
    except (ValueError, OverflowError):
        sys.exit("Invalid event fixture; see the input contract.")
