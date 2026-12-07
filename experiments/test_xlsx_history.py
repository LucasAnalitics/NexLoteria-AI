import importlib.util
import io
import unittest

from app.analytics.history import parse_history
from app.analytics.xlsx_history import convert


@unittest.skipUnless(importlib.util.find_spec("openpyxl"), "openpyxl não instalado")
class XlsxTests(unittest.TestCase):
    def convert_fixture(self, date="01/01/2020", first=1, headers=None):
        from openpyxl import Workbook
        book = Workbook()
        sheet = book.active
        sheet.append(headers or ["Concurso", "Data", "B1", "B2", "B3", "B4", "B5", "B6"])
        sheet.append([1, date, first, 2, 3, 4, 5, 6])
        buffer = io.BytesIO()
        book.save(buffer)
        book.close()
        return convert(buffer.getvalue(), "megasena", "https://example.invalid/synthetic",
                       "Concurso", "Data", [f"B{i}" for i in range(1, 7)])

    def test_valid(self):
        records = parse_history(self.convert_fixture(), "https://example.invalid/synthetic")
        self.assertEqual(records[0].numbers, (1, 2, 3, 4, 5, 6))

    def test_formula(self):
        with self.assertRaises(ValueError):
            self.convert_fixture(first="=1+0")

    def test_duplicate_number(self):
        with self.assertRaises(ValueError):
            self.convert_fixture(first=2)

    def test_missing_headers(self):
        with self.assertRaises(ValueError):
            self.convert_fixture(headers=["x", "Data", "B1", "B2", "B3", "B4", "B5", "B6"])
