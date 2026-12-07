import unittest
from app.analytics.hybrid import PROFILES,hybrid_group,joint_threshold,objective
from app.analytics.optimization import joint_award_count,_mask
from app.analytics.exact_coverage import all_masks,enumerate_group

class HybridTests(unittest.TestCase):
    def test_threshold_joint_matches_existing_formula(self):
        for overlap in range(5,16):
            self.assertEqual(joint_threshold(overlap,11),joint_award_count(overlap))
            seq=[joint_threshold(overlap,t) for t in (11,12,13,14)]
            self.assertEqual(seq,sorted(seq,reverse=True))

    def test_reproducible_and_valid(self):
        for profile in PROFILES:
            report=hybrid_group(profile,8001)
            self.assertEqual(report,hybrid_group(profile,8001))
            games=report["games"]
            self.assertEqual(len(set(map(tuple,games))),5)
            self.assertTrue(all(len(set(g))==15 and all(1<=n<=25 for n in g) for g in games))
            self.assertEqual(report["objective"],objective(tuple(map(_mask,games)),profile))
            self.assertLessEqual(report["objective"],report["initial_objective"])

    def test_cumulative_counts_overlap_safe(self):
        r=enumerate_group(all_masks(6,3),[[1,2,3],[2,3,4]],population=6,draw_size=3,ticket_size=3,minimum=2)
        self.assertEqual(r["at_least"][0]["outcomes_with_threshold"],r["outcomes_with_any_award"])
        self.assertEqual(r["at_least"][1]["outcomes_with_threshold"],2)

    def test_reject_unknown_profile(self):
        with self.assertRaises(ValueError): hybrid_group("unknown",1)

    def test_historical_has_equal_counts_and_rejects_gap(self):
        from validate_hybrid_historical import evaluate
        from test_benchmark import fixture
        def encode(rows):
            return ("modalidade,concurso,data,dezenas\n"+"".join(f"{r.modality},{r.contest},{r.drawn_on.isoformat()},{' '.join(map(str,r.numbers))}\n" for r in rows)).encode()
        rows=fixture(n=200)
        result=evaluate(encode(rows),"https://example.invalid/historical.csv")
        self.assertEqual(result["evaluated_count"],60)
        self.assertEqual(result["source_status"],"declared_not_authenticated")
        for m in result["methods"].values():
            self.assertEqual(m["portfolio_draw_observations"],480)
            self.assertEqual(m["ticket_draw_observations"],2400)
        with self.assertRaises(ValueError):
            evaluate(encode(rows[1:]),"https://example.invalid/historical.csv")
