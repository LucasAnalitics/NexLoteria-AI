import unittest
from itertools import combinations
from math import comb
from app.analytics.exact_coverage import all_masks,enumerate_group


class ExactCoverageTests(unittest.TestCase):
    def test_small_universe_against_independent_sets(self):
        outcomes=all_masks(6,3)
        games=[[1,2,3],[2,3,4],[4,5,6]]
        report=enumerate_group(outcomes,games,population=6,draw_size=3,ticket_size=3,minimum=2)
        overlaps=[[len(set(d)&set(g)) for g in games] for d in combinations(range(1,7),3)]
        self.assertEqual(report["outcomes"],20)
        self.assertEqual(report["outcomes_with_any_award"],sum(any(k>=2 for k in row) for row in overlaps))
        self.assertEqual(report["ticket_award_events"],sum(sum(k>=2 for k in row) for row in overlaps))
        self.assertEqual([t["outcomes_with_tier"] for t in report["tiers"]],[sum(k in row for row in overlaps) for k in (2,3)])

    def test_identical_size_full_matches_distinct(self):
        r=enumerate_group(all_masks(8,4),[[1,2,3,4],[5,6,7,8]],population=8,draw_size=4,ticket_size=4,minimum=4)
        self.assertEqual(r["outcomes_with_any_award"],2)
        self.assertEqual(r["outcomes"],comb(8,4))

    def test_guards(self):
        with self.assertRaises(ValueError): all_masks(31,15)
        outcomes=all_masks(6,3)
        for bad in ([[1,2,3],[3,2,1]],[[1,1,2]],[[1,2,9]]):
            with self.assertRaises(ValueError):
                enumerate_group(outcomes,bad,population=6,draw_size=3,ticket_size=3,minimum=2)
        with self.assertRaises(ValueError):
            enumerate_group(outcomes[:-1],[[1,2,3]],population=6,draw_size=3,ticket_size=3,minimum=2)
