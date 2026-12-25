"""Synthetic affected-build cache model, not an Nx/Turbo/package-manager benchmark."""
from dataclasses import dataclass
from hashlib import sha256
import json
import unittest


DEPENDENCIES = {"app": ("ui",), "ui": ("shared",), "shared": (), "docs": ()}
SOURCES = {"app": "page", "ui": "button", "shared": "contract-v1", "docs": "guide"}
CONFIG = {"app": "default", "ui": "default", "shared": "gen-schema-v1", "docs": "default"}


@dataclass(frozen=True)
class Artifact:
    source: str
    config: str
    dependencies: tuple["Artifact", ...]


def workspace_build(cache, sources, config, *, omit_dependency_keys=False):
    """Fingerprint task input and dependency task fingerprints; model pure builds."""
    resolved = {}
    executed = set()

    def visit(task):
        if task in resolved:
            return resolved[task]
        deps = [visit(name) for name in DEPENDENCIES[task]]
        inputs = [task, sources[task], config[task]]
        if not omit_dependency_keys:
            inputs.append([key for key, _ in deps])
        key = sha256(json.dumps(inputs, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
        if key not in cache:
            # Visible artifact includes what consumers actually read, including
            # dependency outputs; a stale consumer fingerprint is observable.
            cache[key] = Artifact(sources[task], config[task], tuple(artifact for _, artifact in deps))
            executed.add(task)
        resolved[task] = (key, cache[key])
        return resolved[task]

    for task in DEPENDENCIES:
        visit(task)
    return resolved, executed


def shared_contract_seen_by_app(build):
    return build["app"][1].dependencies[0].dependencies[0]


class BuildCacheContractTests(unittest.TestCase):
    def test_transitive_invalidation_rebuilds_consumers_not_independent_task(self):
        cache = {}
        old, initially_executed = workspace_build(cache, SOURCES, CONFIG)
        self.assertEqual(initially_executed, set(DEPENDENCIES))
        repeated, executed = workspace_build(cache, SOURCES, CONFIG)
        self.assertEqual(repeated, old)
        self.assertEqual(executed, set())

        changed = dict(SOURCES, shared="contract-v2")
        new, executed = workspace_build(cache, changed, CONFIG)
        self.assertEqual(executed, {"shared", "ui", "app"})
        self.assertEqual(new["docs"], old["docs"])
        self.assertEqual(shared_contract_seen_by_app(new).source, "contract-v2")
        self.assertEqual(workspace_build(cache, changed, CONFIG)[1], set())

    def test_relevant_generator_config_change_also_invalidates_consumers(self):
        cache = {}
        old, _ = workspace_build(cache, SOURCES, CONFIG)
        changed = dict(CONFIG, shared="gen-schema-v2")
        new, executed = workspace_build(cache, SOURCES, changed)
        self.assertEqual(executed, {"shared", "ui", "app"})
        self.assertEqual(new["docs"], old["docs"])
        self.assertEqual(shared_contract_seen_by_app(new).config, "gen-schema-v2")

    def test_negative_control_source_only_keys_return_stale_consumer_artifact(self):
        cache = {}
        old, _ = workspace_build(cache, SOURCES, CONFIG, omit_dependency_keys=True)
        changed = dict(SOURCES, shared="contract-v2")
        stale, executed = workspace_build(cache, changed, CONFIG, omit_dependency_keys=True)
        self.assertEqual(executed, {"shared"})
        self.assertEqual(stale["app"], old["app"])
        self.assertEqual(shared_contract_seen_by_app(stale).source, "contract-v1")
        self.assertNotEqual(shared_contract_seen_by_app(stale).source, changed["shared"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
