from fractions import Fraction
from math import comb
import unittest

from app.analytics.catalog import catalog
from app.analytics.history import parse_history
from app.analytics.probability import MODALITIES, describe, distribution

HEADER = "modalidade,concurso,data,dezenas\n"
SOURCE = "https://example.invalid/synthetic"


class ModalityTests(unittest.TestCase):
    def test_registry(self):
        items = catalog()
        self.assertEqual(len(items), 11)
        self.assertEqual(len({x["id"] for x in items}), 11)
        self.assertEqual(sum(x["status"] == "planned" for x in items), 5)

    def test_lotomania_zero_prize(self):
        m = MODALITIES["lotomania"]
        p = distribution(m)
        self.assertEqual(p[0], p[20])
        self.assertEqual(p[20], Fraction(comb(50, 20), comb(100, 20)))
        self.assertEqual([x["matches"] for x in describe("lotomania")["tiers"]], [20,19,18,17,16,15,0])

    def test_zero_allowed_only_lotomania(self):
        row = "lotomania,1,2020-01-01," + " ".join(map(str, range(20))) + "\n"
        self.assertEqual(parse_history((HEADER + row).encode(), SOURCE)[0].numbers[0], 0)
        with self.assertRaises(ValueError):
            parse_history((HEADER + "megasena,1,2020-01-01,0 1 2 3 4 5\n").encode(), SOURCE)

    def test_lotomania_100_rejected(self):
        row = "lotomania,1,2020-01-01," + " ".join(map(str, [100, *range(1,20)]))
        with self.assertRaises(ValueError):
            parse_history((HEADER + row).encode(), SOURCE)

    def test_partial_scopes(self):
        for key in ("timemania", "diadesorte"):
            self.assertIn("não incluído", describe(key)["scope"])
            self.assertEqual(next(x["status"] for x in catalog() if x["id"] == key), "partial")
