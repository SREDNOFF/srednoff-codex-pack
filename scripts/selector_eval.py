"""Score selector outputs, never the echoed brief or human-readable report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from skill_catalog import SKILLS, index, select_profile, selector_module


def validate_fixtures(fixtures: list[dict]) -> None:
    if not isinstance(fixtures, list) or not fixtures:
        raise ValueError("selector fixtures must be a nonempty list")
    seen = set()
    for number, fixture in enumerate(fixtures, 1):
        if not isinstance(fixture, dict):
            raise ValueError(f"fixture {number} must be an object")
        fixture_id = fixture.get("id")
        if not isinstance(fixture_id, str) or not fixture_id.strip():
            raise ValueError(f"fixture {number} must have a nonempty id")
        if fixture_id.strip() in seen:
            raise ValueError(f"duplicate fixture id: {fixture_id}")
        seen.add(fixture_id.strip())
        brief = fixture.get("brief")
        if not isinstance(brief, str) or not brief.strip():
            raise ValueError(f"fixture {fixture_id} must have a nonempty brief")
        if fixture.get("budget", "balanced") not in ("lean", "balanced", "deep", "turbo"):
            raise ValueError(f"fixture {fixture_id} has invalid budget")
        assertions = []
        for field in ("expectedAny", "expectedAll", "excludedSkills"):
            values = fixture.get(field, [])
            if not isinstance(values, list) or any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"fixture {fixture_id} {field} must be a list of nonempty strings")
            assertions.extend(values)
        if not assertions:
            raise ValueError(f"fixture {fixture_id} must have at least one assertion")


def validate_fixture_references(fixtures: list[dict], library: list[dict], kernel: list[dict]) -> None:
    skill_names = {row["name"] for row in library}
    labels = skill_names | {record[key] for record in kernel for key in ("id", "domain_id", "capability_slug")}
    for fixture in fixtures:
        for field, universe in (("expectedAny", labels), ("expectedAll", labels), ("excludedSkills", skill_names)):
            unknown = sorted(set(fixture.get(field, [])) - universe)
            if unknown:
                raise ValueError(f"fixture {fixture['id']} {field} contains unknown labels: {', '.join(unknown)}")


def evaluate(fixtures: list[dict], skills: Path, project: Path, maximum: int = 16,
             project_scan: bool | str = True) -> dict:
    validate_fixtures(fixtures)
    if not 1 <= maximum <= 48:
        raise ValueError("max must be between 1 and 48")
    mode = "auto" if project_scan is True else "off" if project_scan is False else project_scan
    if mode not in {"auto", "full", "off"}:
        raise ValueError("project scan must be auto, full, or off")
    if mode != "off" and not project.is_dir():
        raise ValueError(f"project directory not found: {project}")
    if not skills.is_dir():
        raise ValueError(f"skills root directory not found: {skills}")
    module = selector_module(skills)
    library = module.prepare_skill_index(index(skills))
    kernel = module.load_json(skills / "quality-cost-skill-kernel/references/core-3000-capabilities.json")
    validate_fixture_references(fixtures, library, kernel)
    max_files, read_snippets = module.project_scan_settings(mode)
    files, _, snippets = module.walk_project(project, max_files=max_files,
                                             read_snippets=read_snippets) if max_files > 0 else ([], {}, "")
    project_text = module.normalize("\n".join(files) + "\n" + snippets)
    mapping_cache = {}
    original_mapping = module.map_existing_skills
    def cached_mapping(record, skill_index, limit=3):
        key = (record["id"], limit)
        if key not in mapping_cache:
            mapping_cache[key] = original_mapping(record, skill_index, limit)
        return [dict(item) for item in mapping_cache[key]]
    module.map_existing_skills = cached_mapping
    results = []
    for fixture in fixtures:
        brief = module.normalize(fixture["brief"])
        budget = fixture.get("budget", "balanced")
        output = module.enrich_selected(module.select_records(kernel, brief, project_text, files, budget, maximum),
                                        library, brief, budget)
        names = {item["name"] for row in output for item in row.get("mapped_skills", [])}
        labels = selected_labels(output)
        expected_any = fixture.get("expectedAny", [])
        expected_all = fixture.get("expectedAll", [])
        excluded = fixture.get("excludedSkills", [])
        missing = sorted(set(expected_all) - labels)
        unwanted = sorted(set(excluded) & names)
        any_ok = matches_any(expected_any, labels)
        results.append({"id": fixture["id"], "passed": any_ok and not missing and not unwanted,
                        "missing": missing, "unwanted": unwanted, "mapped_skills": sorted(names)})
    return {"total": len(results), "passed": sum(row["passed"] for row in results),
            "failed": sum(not row["passed"] for row in results), "results": results,
            "scope": "Deterministic routing only; not model task quality."}


def evaluate_actual_profiles(fixtures: list[dict], skills: Path, maximum: int = 4,
                             max_entrypoint_chars: int = 8000) -> dict:
    """Score direct ordinary profiles, not special routed modes or kernel candidates."""
    validate_fixtures(fixtures)
    if not 1 <= maximum <= 48 or max_entrypoint_chars < 1:
        raise ValueError("invalid profile limits")
    if not skills.is_dir():
        raise ValueError(f"skills root directory not found: {skills}")
    # Only distributed skill names are valid in this mode, not kernel IDs or
    # domain labels that may appear in ranking output but never in a profile.
    validate_fixture_references(fixtures, index(skills), [])
    results = []
    for fixture in fixtures:
        with tempfile.TemporaryDirectory(prefix="srednoff-profile-eval-") as temp:
            output = select_profile(skills, Path(temp), fixture["brief"],
                                    fixture.get("budget", "balanced"),
                                    maximum, max_entrypoint_chars)
        selected = output["selected"]
        names = set(selected)
        missing = sorted(set(fixture.get("expectedAll", [])) - names)
        unwanted = sorted(set(fixture.get("excludedSkills", [])) & names)
        any_ok = matches_any(fixture.get("expectedAny", []), names)
        results.append({"id": fixture["id"], "passed": any_ok and not missing and not unwanted,
                        "expected_any_matched": any_ok, "missing": missing, "unwanted": unwanted,
                        "selected": selected, "entrypoint_chars": output["entrypoint_chars"]})
    passed = sum(row["passed"] for row in results)
    return {"total": len(results), "passed": passed, "failed": len(results) - passed,
            "results": results, "max_skills": maximum, "max_entrypoint_chars": max_entrypoint_chars,
            "scope": "Direct ordinary preview profiles on empty temporary projects; membership/exclusion assertions, not exact-set accuracy; excludes special routed modes and model task quality."}


def selected_labels(output: list[dict]) -> set[str]:
    return ({item["name"] for row in output for item in row.get("mapped_skills", [])}
            | {row["domain_id"] for row in output}
            | {row["id"] for row in output}
            | {row["capability_slug"] for row in output})


def matches_any(expected: list[str], labels: set[str]) -> bool:
    return not expected or bool(set(expected) & labels)


def read_fixtures(path: Path) -> list[dict]:
    # Duplicate fields silently replace earlier assertions with the ordinary
    # JSON decoder. Reject them before any fixture enters the denominator.
    def unique_keys(pairs):
        data = {}
        for key, value in pairs:
            if key in data:
                preview = ascii(key[:80]) + ("..." if len(key) > 80 else "")
                raise ValueError(f"duplicate JSON key: {preview}")
            data[key] = value
        return data

    def reject_constant(value):
        raise ValueError(f"invalid JSON constant: {value}")

    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys,
                      parse_constant=reject_constant)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--skills-root", type=Path, default=SKILLS)
    parser.add_argument("--project", type=Path, help="Project for kernel evaluation only (default: current directory).")
    parser.add_argument("--max", type=int, help="Maximum selections (default: 16 for kernel evaluation, 4 for actual profiles).")
    parser.add_argument("--project-scan", choices=["auto", "full", "off"], default="auto",
                        help="Disable shared project signals for context-free fixtures.")
    parser.add_argument("--actual-profile", action="store_true",
                        help="Score direct ordinary preview profiles in empty temporary projects; excludes special routed modes; skill names only.")
    parser.add_argument("--max-entrypoint-chars", type=int,
                        help="Instruction body budget for --actual-profile (default: 8000).")
    args = parser.parse_args()
    maximum = args.max if args.max is not None else (4 if args.actual_profile else 16)
    if not 1 <= maximum <= 48:
        parser.error("--max must be between 1 and 48")
    if args.actual_profile and args.project is not None:
        parser.error("--project is not supported with --actual-profile (empty isolated projects)")
    if not args.actual_profile and args.max_entrypoint_chars is not None:
        parser.error("--max-entrypoint-chars requires --actual-profile")
    max_entrypoint_chars = args.max_entrypoint_chars if args.max_entrypoint_chars is not None else 8000
    try:
        fixtures = read_fixtures(args.fixtures)
        if args.actual_profile:
            if args.project_scan != "off":
                parser.error("--actual-profile requires --project-scan off (empty isolated projects)")
            result = evaluate_actual_profiles(fixtures, args.skills_root, maximum, max_entrypoint_chars)
        else:
            result = evaluate(fixtures, args.skills_root, (args.project or Path(".")).resolve(), maximum, args.project_scan)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(result["failed"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
