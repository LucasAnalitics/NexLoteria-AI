from datetime import date
from random import Random
import unittest

from app.analytics.audit import audit
from app.analytics.history import DrawRecord


def fixture(repeated=False):
    rng = Random(12)
    return [DrawRecord("megasena", n, date(2020, 1, 1),
            tuple(range(1, 7)) if repeated else tuple(rng.sample(range(1, 61), 6)),
            "https://example.invalid/synthetic", "0" * 64) for n in range(1, 41)]


class AuditTests(unittest.TestCase):
    def test_seeded_reproducibility(self):
        a = audit(fixture(), "megasena", 99)
        self.assertEqual(a, audit(fixture(), "megasena", 99))
        self.assertTrue(all(0 < t["p_value"] <= t["p_adjusted"] <= 1 for t in a["tests"]))

    def test_deliberately_nonrandom_fixture(self):
        report = audit(fixture(True), "megasena", 99)
        self.assertTrue(all(t["p_adjusted"] == 0.02 for t in report["tests"]))

    def test_gap_rejected(self):
        with self.assertRaises(ValueError):
            audit(fixture()[:20] + fixture()[21:], "megasena", 99)

    def test_low_sample_rejected(self):
        with self.assertRaises(ValueError):
            audit(fixture()[:5], "megasena", 99)

    def test_limit_rejected(self):
        with self.assertRaises(ValueError):
            audit(fixture(), "megasena", 2000)
