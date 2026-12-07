import json
import unittest
from datetime import datetime, timezone
from app.analytics.prospective import prepare,score

def draw(contest):
    return json.dumps({"tipoJogo":"LOTOFACIL","numero":contest,"dataApuracao":"01/01/2020","listaDezenas":[str(x) for x in range(1,16)]}).encode()

class ProspectiveTests(unittest.TestCase):
    def test_prepare_and_score_window(self):
        m=prepare(draw(100),datetime(2020,1,1,tzinfo=timezone.utc))
        self.assertEqual(m["payload"]["first_target"],101)
        self.assertEqual(m["payload"]["last_target"],150)
        self.assertEqual(m["payload"]["timestamp_status"],"local_unwitnessed")
        r=score(m,{i:draw(i) for i in range(101,151)})
        self.assertEqual(r["draw_count"],50)
        self.assertEqual(len(r["methods"]),6)
        for method in r["methods"].values():
            self.assertEqual(method["portfolio_draw_observations"],400)

    def test_tamper_and_incomplete_window(self):
        m=prepare(draw(100),datetime(2020,1,1,tzinfo=timezone.utc))
        with self.assertRaises(ValueError): score(m,{101:draw(101)})
        m["payload"]["first_target"]=102
        with self.assertRaises(ValueError): score(m,{i:draw(i) for i in range(101,151)})
