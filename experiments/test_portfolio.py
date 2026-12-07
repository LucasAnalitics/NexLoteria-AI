from dataclasses import replace
import unittest

from app.analytics.portfolio import _measure, portfolio_report, SEEDS, GAMES_PER_PORTFOLIO
from app.analytics.probability import MODALITIES
from app.analytics.lab import lab_report
from test_benchmark import fixture
from test_lab import rows


class PortfolioTests(unittest.TestCase):
    def test_exact_counts_and_multiple_tiers(self):
        rules = MODALITIES["megasena"]
        draw = set(range(1, 7))
        portfolios = [[draw, {1, 2, 3, 4, 7, 8}, {1, 2, 3, 4, 9, 10}],
                      [{21, 22, 23, 24, 25, 26}] * 3]
        report = _measure([draw], portfolios, rules)
        self.assertEqual(report["portfolio_draw_observations"], 2)
        self.assertEqual(report["ticket_draw_observations"], 6)
        self.assertEqual(report["portfolios_with_any_numerical_prize"], 1)
        self.assertEqual(report["portfolios_without_numerical_prize"], 1)
        self.assertEqual(report["tickets_with_numerical_prize"], 3)
        self.assertEqual(report["tiers"], [
            {"matches": 6, "portfolios_with_tier": 1, "tickets_with_tier": 1},
            {"matches": 5, "portfolios_with_tier": 0, "tickets_with_tier": 0},
            {"matches": 4, "portfolios_with_tier": 1, "tickets_with_tier": 2},
        ])

    def test_zero_matches_is_a_lotomania_tier(self):
        report = _measure([set(range(20))], [[set(range(20, 70))]], MODALITIES["lotomania"])
        self.assertEqual(report["portfolios_with_any_numerical_prize"], 1)
        self.assertEqual(report["tiers"][-1]["matches"], 0)
        self.assertEqual(report["tiers"][-1]["tickets_with_tier"], 1)

    def test_frozen_equal_size_all_modalities(self):
        for modality, rules in MODALITIES.items():
            with self.subTest(modality=modality):
                holdout = fixture(modality)[210:]
                report = portfolio_report(holdout, modality)
                self.assertEqual(report["holdout_draws"], 90)
                self.assertEqual(report["scope"], rules.scope)
                for metrics in report["strategies"].values():
                    n = len(holdout) * len(SEEDS)
                    self.assertEqual(metrics["portfolio_draw_observations"], n)
                    self.assertEqual(metrics["ticket_draw_observations"], n * GAMES_PER_PORTFOLIO)
                    self.assertEqual(metrics["portfolios_with_any_numerical_prize"] + metrics["portfolios_without_numerical_prize"], n)
                    self.assertEqual(sum(t["tickets_with_tier"] for t in metrics["tiers"]), metrics["tickets_with_numerical_prize"])
                    self.assertEqual(tuple(t["matches"] for t in metrics["tiers"]), rules.prize_matches)

    def test_portfolios_do_not_depend_on_test_data(self):
        holdout = fixture()[210:]
        actual = portfolio_report(holdout, "lotofacil")
        self.assertEqual(actual, portfolio_report(holdout, "lotofacil"))
        alternative = portfolio_report([replace(r, numbers=tuple(range(1, 16))) for r in holdout], "lotofacil")
        for strategy in actual["strategies"]:
            self.assertEqual(actual["strategies"][strategy]["portfolio_sha256"], alternative["strategies"][strategy]["portfolio_sha256"])

    def test_invalid_holdout(self):
        holdout = fixture()[210:]
        for invalid in (holdout[:59], holdout[::-1], holdout[:10] + holdout[11:], [replace(holdout[0], numbers=(1,)*15)] + holdout[1:]):
            with self.assertRaises(ValueError):
                portfolio_report(invalid, "lotofacil")

    def test_lab_uses_reserved_period_and_quality_gate(self):
        report = lab_report(rows(), "lotofacil")["report"]
        comparison = report["portfolio_comparison"]
        self.assertEqual(comparison["first_contest"], report["holdout"]["first"])
        self.assertEqual(comparison["last_contest"], report["holdout"]["last"])
        self.assertIsNone(lab_report(fixture(), "lotofacil")["report"])
