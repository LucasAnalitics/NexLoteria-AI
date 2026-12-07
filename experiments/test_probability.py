import unittest
from fractions import Fraction
from math import comb

from app.analytics.probability import MODALITIES, describe, distribution


class ProbabilityTests(unittest.TestCase):
    def test_normalized(self):
        for modality in MODALITIES.values():
            self.assertEqual(sum(distribution(modality).values()), 1)

    def test_expected_overlap(self):
        for m in MODALITIES.values():
            self.assertEqual(
                sum(k * p for k, p in distribution(m).items()),
                Fraction(m.draw * m.ticket, m.population),
            )

    def test_jackpot_odds(self):
        for m in MODALITIES.values():
            self.assertEqual(distribution(m)[m.draw], Fraction(comb(m.ticket, m.draw), comb(m.population, m.draw)))

    def test_lotofacil_known_count(self):
        self.assertEqual(describe("lotofacil")["total_combinations"], 3268760)

    def test_megasena_known_count(self):
        self.assertEqual(describe("megasena")["total_combinations"], 50063860)

    def test_quina_known_count(self):
        self.assertEqual(describe("quina")["total_combinations"], 24040016)

    def test_prize_tiers(self):
        for key, m in MODALITIES.items():
            self.assertEqual([t["matches"] for t in describe(key)["tiers"]], list(m.prize_matches))


if __name__ == "__main__":
    unittest.main()
