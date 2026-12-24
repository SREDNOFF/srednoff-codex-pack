"""Synthetic rollout decision contract for two versioned projections."""

import json
import unittest


class Rollout:
    def __init__(self):
        self.log = {1: "created", 2: "packed"}
        self.projections = {"old": 2, "new": 0}
        self.reader_compatible = {"old": True, "new": False}
        self.serving = "old"

    def deliver(self, target, version):
        if version not in self.log:
            raise ValueError("revision absent from authoritative log")
        self.projections[target] = max(version, self.projections[target])

    def switch(self, target):
        if not self.reader_compatible[target] or self.projections[target] != max(self.log):
            return False
        self.serving = target
        return True


class ProjectionConsumer:
    def __init__(self, snapshot):
        self.snapshot = snapshot

    def deliver(self, revision):
        if revision > self.snapshot["revision"]:
            self.snapshot["revision"] = revision
            self.snapshot["effects"].append(revision)


class RolloutDecisionTests(unittest.TestCase):
    def test_restart_reuses_snapshot_and_rejects_replayed_effect(self):
        first = ProjectionConsumer({"revision": 0, "effects": []})
        first.deliver(2)
        first.deliver(1)
        persisted = json.dumps(first.snapshot)
        restarted = ProjectionConsumer(json.loads(persisted))
        restarted.deliver(2)
        restarted.deliver(1)
        self.assertIsNot(first, restarted)
        self.assertEqual(restarted.snapshot, {"revision": 2, "effects": [2]})


    def test_explicit_cutover_and_rollback_gates(self):
        rollout = Rollout()
        self.assertFalse(rollout.switch("new"))
        for revision in (2, 1, 2):
            rollout.deliver("new", revision)
        self.assertEqual(rollout.projections["new"], 2)
        self.assertFalse(rollout.switch("new"))  # Caught up is insufficient if reader is incompatible.
        self.assertEqual(rollout.serving, "old")
        rollout.reader_compatible["new"] = True
        self.assertTrue(rollout.switch("new"))

        rollout.log[3] = "shipped"  # An accepted authoritative write after cutover.
        rollout.deliver("new", 3)
        self.assertFalse(rollout.switch("old"))
        self.assertEqual(rollout.serving, "new")  # Old projection would lose visibility of revision 3.
        rollout.deliver("old", 3)
        self.assertTrue(rollout.switch("old"))
        self.assertEqual(rollout.log[rollout.projections[rollout.serving]], "shipped")


if __name__ == "__main__":
    unittest.main()
