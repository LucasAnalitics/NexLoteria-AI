import unittest
from app.analytics.history import parse_history

HEADER = "modalidade,concurso,data,dezenas\n"
VALID = "megasena,1,2020-01-01,6 5 4 3 2 1\n"
SOURCE = "https://example.invalid/synthetic.csv"


class HistoryTests(unittest.TestCase):
    def parse(self, rows):
        return parse_history((HEADER + rows).encode(), SOURCE)

    def test_valid_sorted_and_hashed(self):
        record = self.parse(VALID)[0]
        self.assertEqual(record.numbers, tuple(range(1, 7)))
        self.assertEqual(len(record.source_sha256), 64)
        self.assertEqual(record.source_url, SOURCE)

    def test_identical_duplicate(self):
        self.assertEqual(len(self.parse(VALID * 2)), 1)

    def test_conflicting_duplicate(self):
        with self.assertRaises(ValueError):
            self.parse(VALID + VALID.replace("6 5", "8 5"))

    def test_invalid_records(self):
        for invalid in [VALID.replace("6 5", "6 6"), VALID.replace("6 5", "61 5"),
                        VALID.replace("6 5", "5"), VALID.replace(",1,", ",0,"),
                        VALID.replace("2020-01-01", "2099-01-01"),
                        VALID.replace("megasena", "unknown"), VALID.rstrip() + ",extra\n"]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.parse(invalid)

    def test_empty(self):
        with self.assertRaises(ValueError):
            self.parse("")

    def test_bad_source(self):
        with self.assertRaises(ValueError):
            parse_history((HEADER + VALID).encode(), "http://example.invalid")


if __name__ == "__main__":
    unittest.main()
