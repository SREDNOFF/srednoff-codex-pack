"""Synthetic scorer controls; no real held-out cases or routing/model calls."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ordinary_shadow_eval as evaluator

LABELS = ["csv-workflow", "test-workflow", "documentation-workflow", "database-workflow"]


def fixture(case_id, kind, acceptable=None, excluded=None, language="en", stratum="data"):
    row = {"id": case_id, "brief": "Never echo this private demo brief.", "kind": kind,
           "language": language, "stratum": stratum}
    if acceptable is not None:
        row["acceptable_sets"] = acceptable
    if excluded is not None:
        row["excluded"] = excluded
    return row


def prediction(case_id, *selected):
    return {"id": case_id, "selected": list(selected)}


class ShadowScoringTests(unittest.TestCase):
    def test_strict_sets_ordered_top1_exclusions_and_abstention_separated(self):
        rows = [fixture("single-extra", "single", [["csv-workflow"]]),
                fixture("single-second", "single", [["csv-workflow"]]),
                fixture("multi", "multi", [["csv-workflow", "test-workflow"]], language="ru"),
                fixture("empty", "single", [["csv-workflow"]]),
                fixture("negative-empty", "negative", excluded=["database-workflow"]),
                fixture("negative-other", "negative", excluded=["database-workflow"]),
                fixture("negative-doc", "negative", [["documentation-workflow"]], ["database-workflow"]),
                fixture("negative-exact-empty", "negative", [[]], ["database-workflow"])]
        predictions = [prediction("single-extra", "csv-workflow", "test-workflow"),
                       prediction("single-second", "test-workflow", "csv-workflow"),
                       prediction("multi", "test-workflow", "csv-workflow"), prediction("empty"),
                       prediction("negative-empty"), prediction("negative-other", "csv-workflow"),
                       prediction("negative-doc"), prediction("negative-exact-empty")]
        report = evaluator.evaluate(rows, LABELS, predictions)
        stats = report["metrics"]
        self.assertEqual(stats["single_top1"], evaluator.ratio(1, 3))
        self.assertEqual(stats["positive_complete_recall"], evaluator.ratio(3, 4))
        self.assertEqual(stats["positive_exact_set"], evaluator.ratio(1, 4))
        self.assertEqual(stats["multi_exact_set"], evaluator.ratio(1, 1))
        self.assertEqual(stats["conditional_positive_exact_set"], evaluator.ratio(1, 3))
        self.assertEqual(stats["named_exclusion"], evaluator.ratio(4, 4))
        self.assertEqual(stats["named_exclusion_empty_passes"], 3)
        self.assertEqual(stats["named_exclusion_nonempty_passes"], 1)
        self.assertEqual(stats["strict"], evaluator.ratio(4, 8))
        self.assertEqual(stats["coverage"], evaluator.ratio(4, 8))
        self.assertEqual(stats["abstention"], evaluator.ratio(4, 8))
        self.assertEqual(report["breakdown"]["language"]["ru"]["multi_exact_set"], evaluator.ratio(1, 1))
        self.assertNotIn(rows[0]["brief"], json.dumps(report))
        self.assertEqual(report["planning_only"]["minimum_all_pass_trials"], {"0.9": 29, "0.95": 59, "0.99": 299})

    def test_breakdown_preserves_sorted_groups_and_omits_missing_stratum(self):
        rows = [fixture("z", "single", [[LABELS[0]]], language="ru", stratum="z"),
                fixture("none", "negative", excluded=[LABELS[3]], language="mixed"),
                fixture("a", "multi", [[LABELS[0], LABELS[1]]], language="en", stratum="a")]
        del rows[1]["stratum"]
        report = evaluator.evaluate(rows, LABELS, [prediction("a", LABELS[0], LABELS[1]),
                                                   prediction("z", LABELS[0])])
        self.assertEqual(list(report["breakdown"]["stratum"]), ["a", "z"])
        self.assertEqual([group["total"] for group in report["breakdown"]["stratum"].values()], [1, 1])
        self.assertEqual(report["metrics"]["total"], 3)
        self.assertEqual(report["metrics"]["invalid"], 1)
        self.assertEqual([row["id"] for row in report["results"]], ["z", "none", "a"])
        self.assertEqual(list(report["breakdown"]["language"]), ["en", "mixed", "ru"])

    def test_invalid_predictions_remain_in_denominator_never_count_abstention(self):
        ids = ["missing", "malformed", "duplicate-label", "unknown-label", "too-many", "empty"]
        rows = [fixture(case_id, "single", [["csv-workflow"]]) for case_id in ids[:-1]]
        rows.append(fixture("empty", "negative", excluded=["test-workflow"]))
        predictions = [{"id": "malformed", "selected": "csv-workflow"},
                       prediction("duplicate-label", "csv-workflow", "csv-workflow"),
                       prediction("unknown-label", "not-in-universe"),
                       prediction("too-many", "csv-workflow", "test-workflow", "database-workflow"),
                       prediction("empty")]
        report = evaluator.evaluate(rows, LABELS, predictions, 2)
        self.assertEqual(report["metrics"]["invalid"], 5)
        self.assertEqual(report["metrics"]["strict"], evaluator.ratio(1, 6))
        self.assertEqual(report["metrics"]["positive_exact_set"], evaluator.ratio(0, 5))
        self.assertEqual(report["metrics"]["abstention"], evaluator.ratio(1, 6))
        self.assertEqual(report["metrics"]["conditional_positive_exact_set"], evaluator.ratio(0, 0))
        for row in report["results"][:-1]:
            self.assertFalse(row["valid"])
            self.assertFalse(row["abstained"])
            self.assertFalse(row["strict_passed"])
            self.assertIsNone(row["selected"])
            self.assertIsNotNone(row["invalid_reason"])
        report = evaluator.evaluate([fixture("negative", "negative", excluded=["test-workflow"])], LABELS,
                                    [{"id": "negative", "selected": ["not-in-universe"]}])
        self.assertEqual(report["metrics"]["named_exclusion"], evaluator.ratio(0, 1))

    def test_input_rejects_duplicate_ids_unknown_labels_and_contradictions(self):
        good = fixture("one", "single", [["csv-workflow"]])
        malformed = [[], [good, deepcopy(good)], [fixture("one", "single", [["not-in-universe"]])],
                     [fixture("one", "single", [["csv-workflow"]], ["csv-workflow"])],
                     [fixture("one", "single", [[]])], [fixture("one", "multi", [["csv-workflow"]])],
                     [fixture("one", "negative")], [fixture("one", "negative", [])],
                     [fixture("one", "multi", [["csv-workflow", "test-workflow"], ["test-workflow", "csv-workflow"]])],
                     [fixture("one", "single", [["csv-workflow"]], ["not-in-universe"])] ]
        for rows in malformed:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                evaluator.evaluate(rows, LABELS, [])
        for predictions in ([prediction("unknown")], [prediction("one"), prediction("one")], [None], [{}]):
            with self.subTest(predictions=predictions), self.assertRaises(ValueError):
                evaluator.evaluate([good], LABELS, predictions)
        with self.assertRaises(ValueError):
            evaluator.evaluate([good], LABELS + LABELS, [])
        for limit in (0, 49, True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                evaluator.evaluate([good], LABELS, [], limit)

    def invoke_cli(self, fixtures, predictions, *, encoding="utf-8", raw_fixtures=None):
        with tempfile.TemporaryDirectory() as temp:
            files = {"fixtures": raw_fixtures if raw_fixtures is not None else json.dumps(fixtures, ensure_ascii=False).encode(),
                     "labels": json.dumps(LABELS).encode(), "predictions": json.dumps(predictions, ensure_ascii=False).encode()}
            command = [sys.executable, str(ROOT / "scripts" / "ordinary_shadow_eval.py")]
            for name, content in files.items():
                path = Path(temp) / f"{name}.json"
                path.write_bytes(content)
                command.extend((f"--{name}", str(path)))
            result = subprocess.run(command, capture_output=True, check=False, env=dict(os.environ, PYTHONIOENCODING=encoding))
            return result, {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}

    def test_cli_exit_codes_hashes_and_duplicate_json_key(self):
        rows = [fixture("one", "single", [["csv-workflow"]])]
        good, digest = self.invoke_cli(rows, [prediction("one", "csv-workflow")])
        self.assertEqual(good.returncode, 0)
        self.assertEqual(json.loads(good.stdout)["input_sha256"], digest)
        failed, _ = self.invoke_cli(rows, [])
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(json.loads(failed.stdout)["metrics"]["strict"]["passed"], 0)
        invalid, _ = self.invoke_cli(rows, [], raw_fixtures=b'[{"id":"one","id":"two"}]')
        self.assertEqual(invalid.returncode, 2)
        self.assertFalse(invalid.stdout)
        self.assertIn(b"duplicate JSON key", invalid.stderr)

    def test_unicode_stdout_on_non_unicode_console(self):
        rows = [fixture("сценарий-1", "single", [["csv-workflow"]], language="ru", stratum="данные")]
        result, digest = self.invoke_cli(rows, [prediction("сценарий-1", "csv-workflow")], encoding="cp1252")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.isascii())
        report = json.loads(result.stdout)
        self.assertEqual(report["input_sha256"], digest)
        self.assertEqual(report["results"][0]["id"], "сценарий-1")
        self.assertIn("данные", report["breakdown"]["stratum"])


if __name__ == "__main__":
    unittest.main()
