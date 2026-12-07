from dataclasses import replace
import unittest

from app.analytics.lab import lab_report, declared_caixa
from test_benchmark import fixture


def rows(n=300):
    return [replace(r, source_url="https://loterias.caixa.gov.br/Paginas/lotofacil.aspx")
            for r in fixture(n=n)]


class LabTests(unittest.TestCase):
    def test_empty_and_insufficient(self):
        self.assertEqual(lab_report([], "lotofacil")["status"], "empty")
        r = lab_report(rows(199), "lotofacil")
        self.assertEqual(r["status"], "insufficient")
        self.assertIsNone(r["report"])

    def test_no_fallback_to_synthetic(self):
        report = lab_report(fixture(), "lotofacil")
        self.assertEqual(report["status"], "unverified_source")
        self.assertIsNone(report["report"])

    def test_complete_declared_source(self):
        # Synthetic data with test-only provenance metadata; never persisted.
        r = lab_report(rows(), "lotofacil")
        self.assertEqual(r["status"], "ready")
        self.assertEqual(r["report"]["holdout"]["count"], 90)
        self.assertEqual(r["missing_before_last"], 0)

    def test_gap_from_start_and_inside(self):
        for data in (rows()[1:], rows()[:5] + rows()[6:]):
            r = lab_report(data, "lotofacil")
            self.assertEqual(r["status"], "incomplete")
            self.assertEqual(r["missing_before_last"], 1)
            self.assertIsNone(r["report"])

    def test_duplicates(self):
        self.assertEqual(lab_report(rows() + rows(1), "lotofacil")["status"], "invalid")

    def test_source_rejects_lookalikes(self):
        row = rows(1)[0]
        for url in ("https://caixa.gov.br.example.org", "https://caixa.gov.br@evil.org",
                    "http://caixa.gov.br", "https://caixa.gov.br:444", "https://user@caixa.gov.br"):
            self.assertFalse(declared_caixa(replace(row, source_url=url)))
        self.assertFalse(declared_caixa(replace(row, source_sha256="invalid")))

    def test_limit(self):
        result = lab_report(rows(1) * 10001, "lotofacil")
        self.assertEqual(result["status"], "limit")
        self.assertIsNone(result["report"])
