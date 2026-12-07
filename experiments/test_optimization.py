import unittest
from math import comb
from app.analytics.optimization import (
    METHODS,TOTAL,joint_award_count,research_group,
    _cost,_mask,_greedy,_annealing,
)
from app.analytics.probability import MODALITIES,distribution
from random import Random


class OptimizationTests(unittest.TestCase):
    def test_joint_identical_equals_exact_individual(self):
        p=sum(distribution(MODALITIES["lotofacil"])[k] for k in range(11,16))
        self.assertEqual(joint_award_count(15),p*TOTAL)

    def test_joint_count_independent_bruteforce_partition(self):
        for overlap in range(5,16):
            # Equivalent independent sum over matches in a fixed first ticket.
            expected=0
            for a in range(11,16):
                for shared in range(overlap+1):
                    if not 0<=a-shared<=15-overlap:
                        continue
                    for b in range(15-overlap+1):
                        other=15-a-b
                        if shared+b>=11 and 0<=other<=overlap-5:
                            expected+=comb(overlap,shared)*comb(15-overlap,a-shared)*comb(15-overlap,b)*comb(overlap-5,other)
            self.assertEqual(joint_award_count(overlap),expected)

    def test_all_groups_valid_and_reproducible(self):
        for method in METHODS:
            r=research_group(method,8001)
            self.assertEqual(r,research_group(method,8001))
            games=r["games"]
            self.assertEqual(len(set(map(tuple,games))),5)
            self.assertTrue(all(len(set(g))==15 and all(1<=n<=25 for n in g) for g in games))
            self.assertEqual(r["pairwise_joint_award_count"],_cost(tuple(map(_mask,games))))
            self.assertTrue(0<=r["bonferroni_lower_bound"]<=1)

    def test_annealing_retains_initial_or_better(self):
        self.assertLessEqual(_cost(_annealing(Random(11))),_cost(_greedy(Random(11))))

    def test_invalid(self):
        with self.assertRaises(ValueError): joint_award_count(4)
        with self.assertRaises(ValueError): research_group("unknown",1)

    def test_retrospective_protocol_and_boundaries(self):
        from validate_optimization import evaluate
        from test_benchmark import fixture
        def encode(rows):
            return ("modalidade,concurso,data,dezenas\n"+"".join(
                f"{r.modality},{r.contest},{r.drawn_on.isoformat()},{' '.join(map(str,r.numbers))}\n" for r in rows)).encode()
        rows=fixture(n=200)
        result=evaluate(encode(rows),"https://example.invalid/dados.csv")
        self.assertEqual((result["evaluated_count"],result["first_test"],result["last_test"]),(60,141,200))
        self.assertEqual(result["source_status"],"declared_not_authenticated")
        for metrics in result["methods"].values():
            self.assertEqual(metrics["portfolio_draw_observations"],480)
            self.assertEqual(metrics["ticket_draw_observations"],2400)
            self.assertEqual(metrics["portfolios_with_any_numerical_prize"]+metrics["portfolios_without_numerical_prize"],480)
        with self.assertRaises(ValueError):
            evaluate(encode(rows[1:]),"https://example.invalid/dados.csv")
