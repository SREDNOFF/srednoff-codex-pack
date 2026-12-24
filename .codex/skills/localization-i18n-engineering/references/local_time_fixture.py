"""Synthetic zoneinfo checks, not an application's time-entry policy test."""

from datetime import datetime, timezone
import unittest
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class LocalTimeFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.zone = ZoneInfo("America/New_York")
        except ZoneInfoNotFoundError as exc:
            raise unittest.SkipTest("IANA time-zone data unavailable") from exc

    def test_fold_distinguishes_two_instants(self):
        local = datetime(2024, 11, 3, 1, 30, tzinfo=self.zone)
        instants = [local.replace(fold=i).astimezone(timezone.utc) for i in (0, 1)]
        self.assertEqual([instant.isoformat() for instant in instants], [
            "2024-11-03T05:30:00+00:00", "2024-11-03T06:30:00+00:00",
        ])
        self.assertEqual([instant.astimezone(self.zone).fold for instant in instants], [0, 1])
        self.assertNotEqual(*instants)  # Negative control: equal wall labels are not equal instants.

    def test_gap_cannot_silently_round_trip(self):
        local = datetime(2024, 3, 10, 2, 30, tzinfo=self.zone)
        for fold in (0, 1):
            roundtrip = local.replace(fold=fold).astimezone(timezone.utc).astimezone(self.zone)
            self.assertNotEqual(roundtrip.replace(tzinfo=None), local.replace(tzinfo=None))


if __name__ == "__main__":
    unittest.main()
