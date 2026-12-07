import hashlib
import json
from unittest import TestCase

from app.analytics.third_party import endpoint, parse


def raw(**changes):
    obj = {"loteria": "lotofacil", "concurso": 3846, "data": "04/12/2026",
           "dezenas": [str(n).zfill(2) for n in range(1, 16)]}
    obj.update(changes)
    return json.dumps(obj).encode()


class ThirdPartyTests(TestCase):
    def test_provenance(self):
        data = raw()
        result = parse(data, "lotofacil", 3846)
        self.assertEqual(result.numbers, tuple(range(1, 16)))
        self.assertEqual(result.source_sha256, hashlib.sha256(data).hexdigest())
        self.assertEqual(result.source_url, endpoint("lotofacil", 3846))
        self.assertTrue(result.source_url.startswith("https://loteriascaixa-api.herokuapp.com/"))

    def test_invalid_payloads(self):
        for changes in ({"loteria": "quina"}, {"concurso": 1}, {"concurso": True},
                        {"dezenas": ["01"] * 15}, {"data": "01/01/2099"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                parse(raw(**changes), "lotofacil", 3846)

    def test_fixed_endpoint(self):
        with self.assertRaises(ValueError):
            endpoint("../bad")
        with self.assertRaises(ValueError):
            endpoint("lotofacil", 0)
