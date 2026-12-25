#!/usr/bin/env python3
"""Score paired, pre-recorded ordinary workflow previews; no routing or model calls."""
from __future__ import annotations

import argparse
import hashlib
import json
from math import ceil, log
from pathlib import Path
import re

LABEL = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
KINDS = ("single", "multi", "negative")
LANGUAGES = ("en", "ru", "mixed")


def require_object(value, required, optional=(), *, context):
    if not isinstance(value, dict) or set(required) - value.keys() or value.keys() - (set(required) | set(optional)):
        raise ValueError(f"{context}: invalid object fields")
    return value


def label_list(value, *, context, universe=None, nonempty=False):
    if (not isinstance(value, list) or (nonempty and not value) or
            any(not isinstance(item, str) or not LABEL.fullmatch(item) for item in value)):
        raise ValueError(f"{context}: invalid labels")
    if len(set(value)) != len(value):
        raise ValueError(f"{context}: duplicate labels")
    if universe is not None and not set(value) <= universe:
        raise ValueError(f"{context}: unknown labels: {', '.join(sorted(set(value) - universe))}")
    return value


def identifier(value, context):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{context}: invalid identifier")
    return value


def validate_fixtures(fixtures, labels):
    universe = set(label_list(labels, context="label universe", nonempty=True))
    if not isinstance(fixtures, list) or not fixtures:
        raise ValueError("fixtures must be a nonempty list")
    seen = set()
    for number, row in enumerate(fixtures, 1):
        context = f"fixture {number}"
        require_object(row, ("id", "brief", "kind", "language"), ("stratum", "acceptable_sets", "excluded"), context=context)
        case_id = identifier(row["id"], context)
        context = f"fixture {case_id}"
        if case_id in seen:
            raise ValueError(f"duplicate fixture id: {case_id}")
        seen.add(case_id)
        if not isinstance(row["brief"], str) or not row["brief"].strip():
            raise ValueError(f"{context}: invalid brief")
        if row["kind"] not in KINDS or row["language"] not in LANGUAGES:
            raise ValueError(f"{context}: invalid kind or language")
        if "stratum" in row:
            identifier(row["stratum"], f"{context} stratum")
        excluded = set(label_list(row.get("excluded", []), context=f"{context} excluded", universe=universe))
        if "acceptable_sets" not in row:
            if row["kind"] != "negative" or not excluded:
                raise ValueError(f"{context}: missing required acceptable_sets or exclusion assertion")
            continue
        sets = row["acceptable_sets"]
        if not isinstance(sets, list) or not sets:
            raise ValueError(f"{context}: acceptable_sets must be a nonempty list of label sets")
        unique = set()
        for acceptable in sets:
            accepted = frozenset(label_list(acceptable, context=f"{context} acceptable set", universe=universe))
            if accepted in unique or accepted & excluded:
                raise ValueError(f"{context}: duplicate or contradictory acceptable set")
            unique.add(accepted)
            if row["kind"] == "single" and len(accepted) != 1:
                raise ValueError(f"{context}: single cases require singleton acceptable sets")
            if row["kind"] == "multi" and len(accepted) < 2:
                raise ValueError(f"{context}: multi cases require at least two labels per acceptable set")
    return universe


def pair_predictions(predictions, fixture_ids):
    if not isinstance(predictions, list):
        raise ValueError("predictions must be a list")
    paired = {}
    for number, row in enumerate(predictions, 1):
        if not isinstance(row, dict):
            raise ValueError(f"prediction {number}: cannot pair without a case id")
        case_id = identifier(row.get("id"), f"prediction {number}")
        if case_id not in fixture_ids:
            raise ValueError(f"unknown prediction id: {case_id}")
        if case_id in paired:
            raise ValueError(f"duplicate prediction id: {case_id}")
        paired[case_id] = row
    return paired


def score_case(fixture, prediction, universe, max_selected):
    valid = False
    selected = None
    invalid_reason = None
    if prediction is None:
        invalid_reason = "missing prediction"
    else:
        try:
            require_object(prediction, ("id", "selected"), context="prediction")
            selected = label_list(prediction["selected"], context="prediction selected", universe=universe)
            if len(selected) > max_selected:
                raise ValueError("prediction selected: count limit exceeded")
            valid = True
        except ValueError as exc:
            selected = None
            invalid_reason = str(exc)
    names = set(selected or [])
    acceptable = fixture.get("acceptable_sets")
    exclusion = set(fixture.get("excluded", []))
    exact = (valid and any(names == set(options) for options in acceptable)) if acceptable is not None else None
    positive = fixture["kind"] in ("single", "multi")
    complete = (valid and any(set(options) <= names for options in acceptable)) if positive else None
    top1 = (valid and bool(selected) and any(selected[0] == options[0] for options in acceptable)) if fixture["kind"] == "single" else None
    exclusion_ok = (valid and not names & exclusion) if exclusion else None
    result = {"id": fixture["id"], "kind": fixture["kind"], "language": fixture["language"],
              "valid": valid, "answered": valid and bool(selected), "abstained": valid and not selected,
              "selected": selected, "invalid_reason": invalid_reason,
              "exact_set": exact, "complete_positive_recall": complete, "single_top1": top1,
              "exclusion_passed": exclusion_ok,
              "strict_passed": valid and exact is not False and exclusion_ok is not False}
    if "stratum" in fixture:
        result["stratum"] = fixture["stratum"]
    return result


def ratio(numerator, denominator):
    return {"passed": numerator, "total": denominator, "rate": numerator / denominator if denominator else None}


def metric(rows, field):
    applicable = [row for row in rows if row[field] is not None]
    return ratio(sum(row[field] is True for row in applicable), len(applicable))


def summarize(rows):
    positives = [row for row in rows if row["kind"] != "negative"]
    singles = [row for row in rows if row["kind"] == "single"]
    mixed = [row for row in rows if row["kind"] == "multi"]
    negatives = [row for row in rows if row["kind"] == "negative"]
    exclusions = [row for row in rows if row["exclusion_passed"] is not None]
    return {"total": len(rows), "invalid": sum(not row["valid"] for row in rows),
            "strict": metric(rows, "strict_passed"),
            "coverage": metric(rows, "answered"), "abstention": metric(rows, "abstained"),
            "positive_coverage": metric(positives, "answered"),
            "positive_abstention": metric(positives, "abstained"),
            "single_top1": metric(singles, "single_top1"),
            "positive_complete_recall": metric(positives, "complete_positive_recall"),
            "multi_complete_recall": metric(mixed, "complete_positive_recall"),
            "exact_set": metric(rows, "exact_set"),
            "positive_exact_set": metric(positives, "exact_set"),
            "negative_exact_set": metric(negatives, "exact_set"),
            "single_exact_set": metric(singles, "exact_set"),
            "multi_exact_set": metric(mixed, "exact_set"),
            "conditional_positive_exact_set": metric([row for row in positives if row["answered"]], "exact_set"),
            "named_exclusion": metric(exclusions, "exclusion_passed"),
            "named_exclusion_empty_passes": sum(row["exclusion_passed"] and row["abstained"] for row in exclusions),
            "named_exclusion_nonempty_passes": sum(row["exclusion_passed"] and row["answered"] for row in exclusions)}


def evaluate(fixtures, labels, predictions, max_selected=4):
    if type(max_selected) is not int or not 1 <= max_selected <= 48:
        raise ValueError("max_selected must be an integer between 1 and 48")
    universe = validate_fixtures(fixtures, labels)
    paired = pair_predictions(predictions, {row["id"] for row in fixtures})
    rows = [score_case(row, paired.get(row["id"]), universe, max_selected) for row in fixtures]
    breakdown = {}
    for field in ("language", "kind", "stratum"):
        groups = {}
        for row in rows:
            if field in row:
                groups.setdefault(row[field], []).append(row)
        breakdown[field] = {value: summarize(groups[value]) for value in sorted(groups)}
    return {"scope": "Pre-recorded ordinary preview labels only; not model quality or entrypoint budget.",
            "max_selected": max_selected, "metrics": summarize(rows), "breakdown": breakdown,
            "results": rows,
            "planning_only": {"one_sided_confidence": 0.95,
                              "minimum_all_pass_trials": {str(target): ceil(log(0.05) / log(target))
                                                          for target in (0.90, 0.95, 0.99)},
                              "caveat": "Requires representative independent all-success trials, not a population-confidence claim for this corpus."}}


def strict_json(raw):
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError(f"invalid JSON constant: {value}")

    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys, parse_constant=reject_constant)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--max-selected", type=int, default=4)
    args = parser.parse_args()
    try:
        raw = {name: getattr(args, name).read_bytes() for name in ("fixtures", "labels", "predictions")}
        parsed = {name: strict_json(data) for name, data in raw.items()}
        report = evaluate(parsed["fixtures"], parsed["labels"], parsed["predictions"], args.max_selected)
        report["input_sha256"] = {name: hashlib.sha256(data).hexdigest() for name, data in raw.items()}
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    # ASCII escaping preserves all decoded values even on legacy console code pages.
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return int(report["metrics"]["strict"]["passed"] != len(report["results"]))


if __name__ == "__main__":
    raise SystemExit(main())
