from dataclasses import replace
from datetime import date
from random import Random
import unittest

from app.analytics.benchmark import benchmark
from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES


def fixture(modality="lotofacil", n=300, repeated=False):
    rules = MODALITIES[modality]
    rng = Random(2026)
    return [
        DrawRecord(
            modality, i + 1, date(2020, 1, 1),
            tuple(rules.number_range[:rules.draw]) if repeated else
            tuple(sorted(rng.sample(rules.number_range, rules.draw))),
            "https://example.invalid/synthetic", "0" * 64,
        )
        for i in range(n)
    ]


class BenchmarkTests(unittest.TestCase):
    def test_determinism_and_split(self):
        rows = fixture()
        report = benchmark(rows, "lotofacil")
        self.assertEqual(report, benchmark(rows[::-1], "lotofacil"))
        self.assertEqual(report["train"], {"count": 210, "first": 1, "last": 210})
        self.assertEqual(report["holdout"], {"count": 90, "first": 211, "last": 300})

    def test_uniform_brier_all_modalities(self):
        for name, rules in MODALITIES.items():
            with self.subTest(name=name):
                report = benchmark(fixture(name), name)
                p = rules.draw / rules.population
                self.assertAlmostEqual(report["models"]["uniform"]["brier"], p * (1 - p))
                self.assertEqual(report["models"]["uniform"]["brier_delta_vs_uniform"], 0)

    def test_artificial_signal(self):
        report = benchmark(fixture(repeated=True), "lotofacil")
        for name, metrics in report["models"].items():
            if name != "uniform":
                self.assertLess(metrics["brier_delta_vs_uniform"], 0)
                self.assertLess(metrics["log_loss_delta_vs_uniform"], 0)

    def test_uniform_fixture(self):
        report = benchmark(fixture(), "lotofacil")
        for name, metrics in report["models"].items():
            if name != "uniform":
                self.assertGreater(metrics["brier_delta_vs_uniform"], 0)

    def test_holdout_not_used_for_fitting(self):
        rows = fixture()
        # Replace every held out observation with training-independent repetitions.
        altered = rows[:210] + [replace(r, numbers=tuple(range(1, 16))) for r in rows[210:]]
        from unittest.mock import patch
        from app.analytics import benchmark as module
        original = module._scores
        with patch.object(module, "_scores", wraps=original) as original_call:
            benchmark(rows, "lotofacil")
            first_inputs = [c.args[0] for c in original_call.call_args_list]
            original_call.reset_mock()
            benchmark(altered, "lotofacil")
            self.assertEqual(first_inputs, [c.args[0] for c in original_call.call_args_list])

    def test_invalid_history(self):
        rows = fixture()
        for bad in [rows[:199], rows[:100] + rows[101:],
                    rows + [rows[-1]],
                    [replace(rows[0], numbers=(1,) * 15)] + rows[1:],
                    [replace(rows[0], drawn_on=date(2021, 1, 1))] + rows[1:]]:
            with self.assertRaises(ValueError):
                benchmark(bad, "lotofacil")

    def test_no_per_number_output(self):
        report = benchmark(fixture(), "lotofacil")
        self.assertEqual(set(report["models"]), {"uniform", "historical_frequency",
                         "recent_frequency", "equal_weight_ensemble"})
        self.assertTrue(all(set(m) == {"brier", "marginal_log_loss",
                            "brier_delta_vs_uniform", "log_loss_delta_vs_uniform"}
                            for m in report["models"].values()))
