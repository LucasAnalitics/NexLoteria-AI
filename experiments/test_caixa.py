import hashlib
import json
from pathlib import Path
from unittest import TestCase

from app.analytics.caixa import endpoint, fetch_batch, incremental_plan, parse_response
from app.analytics.history import parse_history


def raw(**changes):
    payload = {"tipoJogo": "MEGASENA", "numero": 1, "dataApuracao": "01/01/2020",
               "listaDezenas": ["06", "05", "04", "03", "02", "01"]}
    payload.update(changes)
    return json.dumps(payload).encode()


class CaixaTests(TestCase):
    def test_validation_and_hash(self):
        data = raw()
        r = parse_response(data, "megasena", 1)
        self.assertEqual(r.numbers, (1, 2, 3, 4, 5, 6))
        self.assertEqual(r.source_sha256, hashlib.sha256(data).hexdigest())
        self.assertTrue(r.source_url.endswith("/megasena/1"))

    def test_bad_payload(self):
        for changes in ({"numero": 2}, {"numero": True}, {"tipoJogo": "QUINA"},
                        {"listaDezenas": ["01"] * 6}, {"dataApuracao": "01/01/2099"},
                        {"listaDezenas": [1, 2, 3, 4, 5, 6]}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                parse_response(raw(**changes), "megasena", 1)

    def test_fixed_endpoint(self):
        with self.assertRaises(ValueError):
            endpoint("../other")
        with self.assertRaises(ValueError):
            endpoint("megasena", 0)

    def test_batch(self):
        records = fetch_batch("megasena", 1, 3,
            getter=lambda m, c: parse_response(raw(numero=c), m, c), pause=lambda _: None)
        self.assertEqual([r.contest for r in records], [1, 2, 3])

    def test_batch_error_aborts(self):
        with self.assertRaises(ValueError):
            fetch_batch("megasena", 1, 3,
                getter=lambda m, c: parse_response(raw(numero=1), m, c), pause=lambda _: None)
        with self.assertRaises(ValueError):
            fetch_batch("megasena", 1, 101)

    def test_verified_reference_csv(self):
        path = Path(__file__).resolve().parents[1] / "data/reference/lotofacil-3846.csv"
        record = parse_history(path.read_bytes(), endpoint("lotofacil"))[0]
        self.assertEqual(record.contest, 3846)
        self.assertEqual(len(record.numbers), 15)

    def test_incremental_plan(self):
        self.assertIsNone(incremental_plan(100, 100))
        self.assertEqual(incremental_plan(100, 105), (101, 105))
        self.assertEqual(incremental_plan(100, 300), (101, 200))
        with self.assertRaises(ValueError):
            incremental_plan(0, 100)
        with self.assertRaises(ValueError):
            incremental_plan(200, 100)
