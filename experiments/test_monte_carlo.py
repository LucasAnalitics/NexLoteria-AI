import unittest
from unittest.mock import patch

from app.analytics.monte_carlo import _mask, _observe, simulate
from app.analytics.probability import MODALITIES, distribution


class MonteCarloTests(unittest.TestCase):
    def test_bitmask_preserves_zero_and_high_numbers(self):
        self.assertEqual((_mask([0, 50, 99]) & _mask([0, 99])).bit_count(), 2)
        self.assertEqual(_mask([0]), 1)

    def test_group_counts_and_overlapping_awards(self):
        draw = _mask([1, 2, 3, 4, 5, 6])
        group = [_mask([1, 2, 3, 4, 5, 6]), _mask([1, 2, 3, 4, 7, 8]), _mask([1, 2, 3, 4, 9, 10])]
        counts, tiers, tickets = _observe(draw, [group], frozenset({4, 5, 6}))
        self.assertEqual((counts, tickets), (1, 3))
        self.assertEqual(tiers, {4: 1, 6: 1})

    def test_zero_tier(self):
        self.assertEqual(_observe(_mask([0]), [[_mask([1])]], frozenset({0})), (1, {0: 1}, 1))

    def test_reproducibility_and_counts(self):
        a = simulate("lotofacil", 100)
        self.assertEqual(a, simulate("lotofacil", 100))
        self.assertEqual(a["data_origin"], "synthetic_uniform_independent")
        n = a["group_draw_observations_per_strategy"]
        for s in a["strategies"].values():
            self.assertEqual(s["groups_with_any_award"] + s["groups_without_award"], n)
            self.assertEqual(s["any_award_rate"], s["groups_with_any_award"]/n)
        u, d = (a["strategies"][key]["any_award_rate"] for key in ("uniform", "diversity"))
        self.assertAlmostEqual(d-u, a["paired_difference"]["diversity_minus_uniform"])

    def test_exact_expectation_and_scopes(self):
        for name, rules in MODALITIES.items():
            report = simulate(name, 5)
            self.assertEqual(report["scope"], rules.scope)
            self.assertAlmostEqual(report["expected_awarded_tickets_per_group"],
                                   5 * float(sum(distribution(rules)[k] for k in rules.prize_matches)))
            self.assertEqual([t["matches"] for t in report["strategies"]["uniform"]["tiers"]], list(rules.prize_matches))

    def test_common_draws_and_degenerate_interval(self):
        from app.analytics import monte_carlo
        original = monte_carlo._observe
        with patch.object(monte_carlo, "_observe", wraps=original) as probe:
            simulate("quina", 10)
            self.assertEqual(len(probe.call_args_list), 20)
            for a, b in zip(probe.call_args_list[::2], probe.call_args_list[1::2]):
                self.assertEqual(a.args[0], b.args[0])
        with patch.object(monte_carlo, "_observe", return_value=(0, {}, 0)):
            report = simulate("quina", 100)
        self.assertIsNone(report["paired_difference"]["approximate_95_interval"])

    def test_invalid_limits(self):
        for value in (True, 0, 1, 2.5, 1_000_001):
            with self.assertRaises(ValueError):
                simulate("quina", value)
