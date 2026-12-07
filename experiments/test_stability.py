import unittest
from validate_stability import METHODS,REPLICATION_SEEDS,groups,summarize,compare,build_report
from app.analytics.portfolio import SEEDS

class StabilityTests(unittest.TestCase):
    def test_all_methods_new_seeds(self):
        self.assertEqual(len(METHODS),8)
        self.assertFalse(set(REPLICATION_SEEDS)&set(SEEDS))
        self.assertEqual(len(REPLICATION_SEEDS),12)

    def test_valid_group_per_method(self):
        for method in METHODS:
            games=groups(method,REPLICATION_SEEDS[0])
            self.assertEqual(games,groups(method,REPLICATION_SEEDS[0]))
            self.assertEqual(len(set(map(tuple,games))),5)
            self.assertTrue(all(len(set(g))==15 and all(1<=n<=25 for n in g) for g in games))

    def test_summary_exact(self):
        r=summarize([1,2,3])
        self.assertEqual((r["mean"],r["median"],r["min"],r["max"]),(2,2,1,3))
        self.assertAlmostEqual(r["population_stddev"],(2/3)**.5)

    def test_complete_protocol_required(self):
        with self.assertRaises(ValueError): compare([])
        with self.assertRaises(ValueError): build_report(5)

    def test_pairing_and_no_cherry_picking(self):
        rows=[]
        for m in METHODS:
            for i,s in enumerate(REPLICATION_SEEDS):
                count=10+i if m=="uniform" else 10+i+(-1 if i%2 else 1)
                r={"outcomes":100,"outcomes_with_any_award":count,"ticket_award_events":60,"at_least":[{"matches":k,"outcomes_with_threshold":count if k==11 else 1} for k in range(11,16)]}
                rows.append((m,s,[[1]],r))
        report=compare(rows)
        self.assertEqual(report["group_outcome_observations"],9600)
        for method in METHODS[1:]:
            self.assertEqual(report["methods"][method]["seeds_above_uniform"],6)
            self.assertEqual(report["methods"][method]["seeds_below_uniform"],6)
            self.assertAlmostEqual(report["methods"][method]["paired_difference_vs_uniform"]["mean"],0)
