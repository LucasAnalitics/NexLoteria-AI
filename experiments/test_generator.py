import unittest
from itertools import combinations
from app.analytics.generator import generate
from app.analytics.probability import MODALITIES


class GeneratorTests(unittest.TestCase):
    def test_all_modalities(self):
        for modality, rules in MODALITIES.items():
            for strategy in ("uniform", "diversity"):
                result = generate(modality, 10, strategy, seed=2026)
                games = result["games"]
                self.assertEqual(len(set(map(tuple, games))), 10)
                for g in games:
                    self.assertEqual(len(g), rules.ticket)
                    self.assertEqual(len(set(g)), rules.ticket)
                    self.assertTrue(all(n in rules.number_range for n in g))
                self.assertEqual(result["distinct_pairs"], len({p for g in games for p in combinations(g, 2)}))

    def test_repeatable_fixture(self):
        self.assertEqual(generate("lotofacil", 5, "diversity", seed=1), generate("lotofacil", 5, "diversity", seed=1))

    def test_rejects_bad_count_and_strategy(self):
        for count in [0, 11, True, 1.5]:
            with self.assertRaises(ValueError):
                generate("quina", count, "uniform")
        with self.assertRaises(ValueError):
            generate("quina", 1, "prediction")

    def test_partial_modes_disclosed(self):
        self.assertIn("não incluído", generate("timemania", 1, "uniform")["scope"])
        self.assertIn("não incluído", generate("diadesorte", 1, "uniform")["scope"])
