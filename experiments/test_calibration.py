from dataclasses import replace
import unittest
from unittest.mock import patch

from app.analytics import calibration
from app.analytics.benchmark import benchmark
from test_benchmark import fixture


class CalibrationTests(unittest.TestCase):
    def test_deterministic_and_matches_frozen_benchmark(self):
        rows = fixture(n=200)
        with patch.object(calibration, "REPLICATES", 39):
            report = calibration.calibrate(rows, "lotofacil")
            self.assertEqual(report, calibration.calibrate(rows[::-1], "lotofacil"))
        baseline = benchmark(rows, "lotofacil")
        self.assertEqual(report["canonical_data_sha256"], baseline["canonical_data_sha256"])
        for name, metric in report["models"].items():
            self.assertAlmostEqual(metric["observed_brier_delta"],
                baseline["models"][name]["brier_delta_vs_uniform"])
            p = metric["monte_carlo_lower_tail_p"]
            self.assertGreaterEqual(p, 1/40)
            self.assertEqual(metric["bonferroni_adjusted_p"], min(1, 3*p))

    def test_holdout_changes_observed_not_null(self):
        rows = fixture(n=200)
        changed = rows[:140] + [replace(r, numbers=tuple(range(1,16)))
                                for r in rows[140:]]
        with patch.object(calibration, "REPLICATES", 39):
            a = calibration.calibrate(rows, "lotofacil")
            b = calibration.calibrate(changed, "lotofacil")
        for name in a["models"]:
            self.assertEqual(a["models"][name]["null_central_95_percent"],
                             b["models"][name]["null_central_95_percent"])
            self.assertEqual(a["models"][name]["null_mean"], b["models"][name]["null_mean"])

    def test_artificial_signal(self):
        with patch.object(calibration, "REPLICATES", 99):
            report = calibration.calibrate(fixture(n=200, repeated=True), "lotofacil")
        for metric in report["models"].values():
            self.assertLess(metric["observed_brier_delta"], metric["null_central_95_percent"][0])
            self.assertEqual(metric["monte_carlo_lower_tail_p"], .01)

    def test_invalid_history_rejected(self):
        with self.assertRaises(ValueError):
            calibration.calibrate(fixture(n=199), "lotofacil")

    def test_all_modalities(self):
        from app.analytics.probability import MODALITIES
        with patch.object(calibration, "REPLICATES", 9):
            for modality in MODALITIES:
                with self.subTest(modality=modality):
                    result = calibration.calibrate(fixture(modality, n=200), modality)
                    self.assertEqual(len(result["models"]), 3)
                    self.assertEqual(result["holdout"]["count"], 60)


if __name__ == "__main__":
    unittest.main()
