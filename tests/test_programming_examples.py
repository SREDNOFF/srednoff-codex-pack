"""Run reviewed ordinary synthetic programming examples in disposable local directories."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / '.codex/skills'


class ProgrammingExamplesTests(unittest.TestCase):
    def run_example(self, command, timeout=60):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(command, cwd=directory, stdin=subprocess.DEVNULL,
                                    capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def assert_unittest_passes(self, output, count, *, skip_reason=None):
        counts = re.findall(r"^Ran (\d+) tests? in [0-9.]+s\s*$", output, re.MULTILINE)
        summaries = re.findall(r"^OK(?: \(([^)]+)\))?\s*$", output, re.MULTILINE)
        self.assertEqual(counts, [str(count)], output)
        if skip_reason and summaries == ['skipped=1'] and count == 1:
            self.skipTest(skip_reason)
        self.assertEqual(summaries, [''], output)

    def python_example(self, skill, filename, count):
        output = self.run_example([sys.executable, '-B', str(SKILLS / skill / 'references' / filename)])
        self.assert_unittest_passes(output, count)

    def test_python_example_rejects_qualified_or_incomplete_success(self):
        for output in ("Ran 1 test in 0.001s\nOK (expected failures=1)\n",
                       "Ran 1 test in 0.001s\nOK (skipped=1)\n",
                       "Ran 10 tests in 0.001s\nOK\n",
                       "Ran 1 test in 0.001s\nlog says OK\n",
                       "Ran 1 test in 0.001s\nOK\nOK\n"):
            with self.subTest(output=output), patch.object(self, 'run_example', return_value=output):
                with self.assertRaises(AssertionError):
                    self.python_example('example', 'example.py', 1)
        with patch.object(self, 'run_example', return_value="Ran 1 test in 0.001s\nOK\n"):
            self.python_example('example', 'example.py', 1)

    def test_backend_partial_batch(self):
        self.python_example('backend-engineer-agent', 'test_partial_batch.py', 4)

    def test_backend_partial_batch_mutation_controls(self):
        fixture = SKILLS / 'backend-engineer-agent/references/test_partial_batch.py'
        original = fixture.read_text(encoding='utf-8')
        before = 'attempts[key] < max_attempts]'
        self.assertEqual(original.count(before), 1, 'review mutation after fixture refactor')
        mutations = (
            before + '[:1]',
            'attempts[next(iter(outcomes))] < max_attempts]',
        )
        for replacement in mutations:
            with self.subTest(mutation=replacement), tempfile.TemporaryDirectory() as directory:
                candidate = Path(directory) / fixture.name
                candidate.write_text(original.replace(before, replacement, 1), encoding='utf-8')
                result = subprocess.run([sys.executable, '-B', str(candidate)], cwd=directory,
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                        encoding='utf-8', errors='replace', timeout=60)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('FAIL: test_multiple_retryable_items_use_individual_budgets', result.stderr)

    def test_cpp_ownership_fixture_release_mutation_controls(self):
        compiler = shutil.which('clang++') or shutil.which('g++')
        if not compiler:
            self.skipTest('C++ compiler unavailable')
        fixture = SKILLS / 'language-specialist-agent/references/owned_projection.cpp'
        original = fixture.read_text(encoding='utf-8')
        before = 'return std::string(source.substr(0, 3));'
        self.assertEqual(original.count(before), 1, 'review mutation after fixture refactor')
        variants = (
            (original, None),
            (original.replace(before, 'return "wrong";', 1), 'prefix did not survive owner mutation'),
            (original.replace(before, 'return source.empty() ? std::string("wrong") : std::string(source.substr(0, 3));', 1), 'empty projection was not empty'),
        )
        for source, diagnostic in variants:
            with self.subTest(diagnostic=diagnostic), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                candidate = root / fixture.name
                candidate.write_text(source, encoding='utf-8')
                binary = root / ('projection.exe' if sys.platform == 'win32' else 'projection')
                built = subprocess.run([compiler, '-std=c++17', '-DNDEBUG', str(candidate), '-o', str(binary)],
                                       cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                       encoding='utf-8', errors='replace', timeout=60)
                self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
                result = subprocess.run([str(binary)], cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                                        text=True, encoding='utf-8', errors='replace', timeout=30)
                if diagnostic is None:
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertEqual(result.stdout.strip(), 'owned projection checks passed')
                else:
                    self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn(diagnostic, result.stderr)
                    self.assertNotIn('owned projection checks passed', result.stdout)

    def test_llm_strict_output_boundary(self):
        self.python_example('agents-sdk-production-workflow', 'test_structured_output_boundary.py', 8)

    def test_llm_delivery_boundary(self):
        self.python_example('prompt-injection-defense', 'test_delivery_boundary.py', 8)

    def test_java_maven_report_receipt(self):
        self.python_example('java-spring-integration', 'test_maven_report_receipt.py', 9)

    def test_refactor_contract(self):
        self.python_example('refactoring-coach-agent', 'test_refactor_contract.py', 4)

    def test_go_public_alias_consumer(self):
        output = self.run_example([sys.executable, '-B',
            str(SKILLS / 'refactoring-coach-agent/references/test_go_alias_consumer.py')], timeout=240)
        self.assert_unittest_passes(output, 1, skip_reason='Go compiler unavailable for alias consumer fixture')

    def test_architecture_rollout_decision(self):
        self.python_example('principal-architect-agent', 'test_rollout_decision.py', 2)

    def test_webgl_async_resource_ownership(self):
        node = self.node((20, 0))
        output = self.run_example([node, '--test', '--test-reporter=tap',
            str(SKILLS / 'webgl-resource-lifecycle/references/async_resource_ownership.test.mjs')])
        self.assert_tap(output, 3)

    def test_node_local_package_exports(self):
        node = self.node((18, 0))
        output = self.run_example([node, str(SKILLS / 'monorepo-boundary-architecture/references/exports-fixture/test_exports.mjs')])
        marker = 'Public package export resolves; private package subpath is rejected.'
        self.assertEqual(output.splitlines().count(marker), 1, output)

    def test_node_local_package_exports_requires_completion_marker(self):
        with patch.object(self, 'node', return_value='/fake/node'):
            for output in ('', 'Unrelated successful output\n',
                           'Public package export resolves; private package subpath is rejected.\n' * 2):
                with self.subTest(output=output), patch.object(self, 'run_example', return_value=output):
                    with self.assertRaises(AssertionError):
                        self.test_node_local_package_exports()

    def test_node_local_package_exports_mutation_controls(self):
        node = self.node((18, 0))
        fixture = SKILLS / 'monorepo-boundary-architecture/references/exports-fixture'
        marker = 'Public package export resolves; private package subpath is rejected.'
        for mutation, diagnostic in (('missing-private', 'ERR_MODULE_NOT_FOUND'),
                                     ('exported-private', 'Missing expected rejection')):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory) / 'exports-fixture'
                shutil.copytree(fixture, root)
                if mutation == 'missing-private':
                    (root / 'private.mjs').unlink()
                else:
                    package = root / 'package.json'
                    manifest = json.loads(package.read_text(encoding='utf-8'))
                    manifest['exports']['./private.mjs'] = './private.mjs'
                    package.write_text(json.dumps(manifest), encoding='utf-8')
                result = subprocess.run([node, str(root / 'test_exports.mjs')], cwd=root,
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                        encoding='utf-8', errors='replace', timeout=60)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(diagnostic, result.stderr)
                self.assertNotIn(marker, result.stdout)

    def test_workspace_boundaries_model(self):
        self.python_example('monorepo-boundary-architecture', 'test_workspace_boundaries.py', 2)

    def test_transitive_build_cache(self):
        self.python_example('monorepo-boundary-architecture', 'test_transitive_build_cache.py', 3)

    def test_backfill_revision(self):
        self.python_example('database-schema-migration-auditor', 'test_backfill_revision.py', 3)

    def test_backfill_revision_mutation_controls(self):
        fixture = SKILLS / 'database-schema-migration-auditor/references/test_backfill_revision.py'
        original = fixture.read_text(encoding='utf-8')
        mutations = (
            ('new_value IS NULL', 'COALESCE(new_value, 0) = 0'),
            ('(observed_value, record_id, observed_revision)',
             '(observed_value or None, record_id, observed_revision)'),
        )
        for before, after in mutations:
            with self.subTest(mutation=after), tempfile.TemporaryDirectory() as directory:
                self.assertEqual(original.count(before), 1, 'review mutation after fixture refactor')
                candidate = Path(directory) / fixture.name
                candidate.write_text(original.replace(before, after, 1), encoding='utf-8')
                result = subprocess.run([sys.executable, '-B', str(candidate)], cwd=directory,
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                        encoding='utf-8', errors='replace', timeout=60)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('FAIL: test_zero_backfill_persists_and_replay_is_a_noop', result.stderr)

    def test_keyset_pagination(self):
        self.python_example('sql-query-plan-optimizer', 'test_keyset_pagination.py', 5)

    def test_keyset_pagination_mutation_controls(self):
        fixture = SKILLS / 'sql-query-plan-optimizer/references/test_keyset_pagination.py'
        original = fixture.read_text(encoding='utf-8')
        mutations = (
            ('ordered = sorted(rows)', 'ordered = sorted(rows, key=lambda record: record[1])',
             1, 'test_noncorrelated_ids_follow_timestamp_then_id'),
            ('ORDER BY ts DESC, id ASC LIMIT ?', 'ORDER BY ts DESC LIMIT ?',
             2, 'test_mixed_order_is_independent_of_physical_tie_order'),
        )
        for before, after, occurrences, test in mutations:
            with self.subTest(mutation=after), tempfile.TemporaryDirectory() as directory:
                self.assertEqual(original.count(before), occurrences, 'review mutation after fixture refactor')
                candidate = Path(directory) / fixture.name
                candidate.write_text(original.replace(before, after), encoding='utf-8')
                result = subprocess.run([sys.executable, '-B', str(candidate)], cwd=directory,
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                        encoding='utf-8', errors='replace', timeout=60)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f'FAIL: {test}', result.stderr)

    def test_transaction_retry_model(self):
        self.python_example('database-engineer-agent', 'test_transaction_retry_contract.py', 2)

    def test_mutation_boundary(self):
        self.python_example('mutation-testing-strategy', 'boundary_mutation_test.py', 5)

    def test_property_examples(self):
        self.python_example('property-based-testing', 'stable_unique_property_test.py', 2)

    def test_api_idempotency_transaction(self):
        self.python_example('api-interface-design', 'test_idempotency_transaction.py', 3)

    def test_contract_interaction(self):
        self.python_example('api-contract-test-generator', 'category_interaction_test.py', 2)

    def test_cross_language_python_vectors(self):
        self.python_example('cross-language-test-gate', 'json_value_vectors_test.py', 2)

    def test_cross_language_node_vectors(self):
        node = self.node((20, 0))
        output = self.run_example([node, '--test', '--test-reporter=tap',
            str(SKILLS / 'cross-language-test-gate/references/json_value_vectors.test.mjs')])
        self.assert_tap(output, 2)

    def reject_changed_vector_inventory(self, filename, command):
        source = SKILLS / 'cross-language-test-gate/references'
        vectors = json.loads((source / 'json_value_vectors.json').read_text(encoding='utf-8'))
        zero = next(row for row in vectors if row['id'] == 'zero')
        for changed in ([zero], vectors + [zero]):
            with self.subTest(vectors=len(changed)), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                candidate = root / filename
                candidate.write_bytes((source / filename).read_bytes())
                (root / 'json_value_vectors.json').write_text(json.dumps(changed), encoding='utf-8')
                result = subprocess.run([*command, str(candidate)], cwd=root, stdin=subprocess.DEVNULL,
                                        capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('shared vector inventory changed', result.stdout + result.stderr)

    def test_cross_language_python_rejects_changed_vector_inventory(self):
        self.reject_changed_vector_inventory('json_value_vectors_test.py', [sys.executable, '-B'])

    def test_cross_language_node_rejects_changed_vector_inventory(self):
        self.reject_changed_vector_inventory('json_value_vectors.test.mjs', [self.node((20, 0)), '--test', '--test-reporter=tap'])

    def test_partial_setup_cleanup(self):
        self.python_example('pytest-fixtures-and-parametrization', 'partial_setup_cleanup_test.py', 2)

    def test_narrowing_snapshot(self):
        self.python_example('python-typing-and-mypy-strictness', 'test_narrowing_snapshot.py', 2)

    def test_asyncio_executor_ownership(self):
        self.python_example('python-async-await-patterns', 'test_executor_ownership.py', 1)

    @unittest.skipUnless(sys.version_info >= (3, 13), 'Queue.shutdown requires Python 3.13+')
    def test_asyncio_queue_shutdown(self):
        self.python_example('python-async-await-patterns', 'test_asyncio_ownership.py', 3)

    def test_python_sdist_wheel_artifact(self):
        if sys.version_info < (3, 12):
            self.skipTest('Python 3.12+ required')
        probe = subprocess.run([sys.executable, '-I', '-B', '-c',
            "import importlib.util,sys; sys.exit(0 if all(importlib.util.find_spec(t) is not None "
            "for t in ('setuptools','wheel')) else 1)"], capture_output=True, timeout=10)
        if probe.returncode == 1:
            self.skipTest('setuptools/wheel unavailable in isolated Python')
        self.assertEqual(probe.returncode, 0, probe.stderr)
        self.python_example('python-packaging-pyproject-poetry-uv', 'test_sdist_wheel.py', 2)

    def test_streamed_utf8(self):
        self.python_example('data-import-export-pipeline', 'streamed_text_fixture.py', 3)

    def test_local_time_fixture(self):
        try:
            ZoneInfo('America/New_York')
        except ZoneInfoNotFoundError:
            self.skipTest('IANA time-zone data unavailable')
        self.python_example('localization-i18n-engineering', 'local_time_fixture.py', 2)

    def assert_tap(self, output, count):
        for field, expected in (("tests", count), ("pass", count), ("fail", 0),
                                ("skipped", 0), ("cancelled", 0), ("todo", 0)):
            observed = re.findall(rf"^# {field} (\d+)\s*$", output, re.MULTILINE)
            self.assertEqual(observed, [str(expected)], output)

    def test_tap_requires_unique_complete_passing_summary(self):
        summary = "# tests 2\n# pass 2\n# fail 0\n# skipped 0\n# cancelled 0\n# todo 0\n"
        self.assert_tap(summary, 2)
        for output in (summary + "# pass 2\n", summary + "# fail 1\n", summary.replace("# todo 0", "# todo 1"),
                       summary.replace("# todo 0\n", ""), summary.replace("# tests 2", "# tests 20")):
            with self.subTest(output=output), self.assertRaises(AssertionError):
                self.assert_tap(output, 2)

    def node(self, minimum):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node runtime unavailable')
        version = subprocess.check_output([node, '--version'], text=True, timeout=10).strip()
        if tuple(map(int, version.lstrip('v').split('.')[:2])) < minimum:
            self.skipTest(f'Node {minimum[0]}.{minimum[1]}+ required')
        return node

    def test_frontend_event_and_state_models(self):
        node = self.node((20, 0))
        output = self.run_example([node, '--test', '--test-reporter=tap',
            str(SKILLS / 'frontend-ui-engineering/references/ime_event_model.test.cjs'),
            str(SKILLS / 'storybook-interaction-tests/references/controlled_state_model.test.cjs')])
        self.assert_tap(output, 4)

    def test_typescript_api_contract_runtime_mutation_controls(self):
        node = self.node((22, 6))
        fixture = SKILLS / 'typescript-strictness-migration/references/api_type_contract.ts'
        self.run_example([node, '--experimental-strip-types', str(fixture)])
        # Ensure runtime evidence covers both a valid failed variant and the
        # integer invariant; compiling the type union alone proves neither.
        original = fixture.read_text(encoding='utf-8')
        mutations = (
            ('return { kind: "failed", data: { code: data.code } };',
             'return undefined;', 'valid failed event lost'),
            (' && Number.isInteger(data.code)', '', 'invalid event admitted'),
        )
        for before, after, diagnostic in mutations:
            with self.subTest(mutation=before), tempfile.TemporaryDirectory() as directory:
                self.assertEqual(original.count(before), 1, 'review mutation after fixture refactor')
                candidate = Path(directory) / fixture.name
                candidate.write_text(original.replace(before, after, 1), encoding='utf-8')
                result = subprocess.run([node, '--experimental-strip-types', str(candidate)],
                                        cwd=directory, stdin=subprocess.DEVNULL, capture_output=True,
                                        text=True, encoding='utf-8', errors='replace', timeout=60)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(diagnostic, result.stderr)

    def test_typescript_optional_index_runtime(self):
        node = self.node((22, 6))
        self.run_example([node, '--experimental-strip-types',
            str(SKILLS / 'typescript-strictness-migration/references/optional_index_contract.ts')])

    def test_typescript_composite_declarations(self):
        if not shutil.which('tsc'):
            self.skipTest('TypeScript compiler unavailable')
        output = self.run_example([sys.executable, '-B',
            str(SKILLS / 'typescript-strictness-migration/references/test_composite_declarations.py')], timeout=150)
        self.assert_unittest_passes(output, 1, skip_reason='Composite declaration rehearsal prerequisites unavailable')

    def test_typescript_optional_index_compiler(self):
        compiler = shutil.which('tsc')
        if not compiler:
            self.skipTest('TypeScript compiler not installed')
        self.run_example([compiler, '--strict', '--exactOptionalPropertyTypes', '--noUncheckedIndexedAccess',
                          '--noEmit', '--target', 'ES2022',
                          str(SKILLS / 'typescript-strictness-migration/references/optional_index_contract.ts')])


if __name__ == '__main__':
    unittest.main()
