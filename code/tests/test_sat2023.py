"""Contract tests for the SAT Competition 2023 adapter (real public data)."""

import os
import unittest

import numpy as np

from certrank.sat2023 import LIMIT, Sat2023, TIMEOUT_SENTINEL
from certrank.certify import REVERSAL

_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "data", "raw")


class TestSat2023(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Sat2023()

    def test_shape_and_sentinel(self):
        d = self.d
        self.assertEqual(d.n_inst, 400)
        self.assertEqual(d.n_solv, 42)
        self.assertEqual(d.limit, 5000.0)
        self.assertEqual(TIMEOUT_SENTINEL, 10000.0)
        # 没有值落在 (limit, sentinel) 之间：超时统一记 10000.0
        mid = (d.T > LIMIT) & (d.T < TIMEOUT_SENTINEL)
        self.assertFalse(mid.any())

    def test_true_time_bounded(self):
        t = self.d.true_time(self.d.solvers[0])
        self.assertEqual(t.shape, (400,))
        self.assertTrue(np.all(t <= LIMIT))

    def test_make_archive_censoring(self):
        d = self.d
        A, B = d.solvers[0], d.solvers[1]
        tA = d.true_time(A)
        tB = d.true_time(B)
        capsA = np.full(d.n_inst, 100.0)
        capsB = np.full(d.n_inst, 100.0)
        arc, _, _ = d.make_archive(A, B, capsA, capsB, a=1.0)
        # 截断（t > cap）→ lo=cap, hi=H；精确（t ≤ cap）→ lo=hi=t
        censA = tA > 100.0
        self.assertTrue(np.all(arc.A_lo[censA] == 100.0))
        self.assertTrue(np.all(arc.A_hi[censA] == LIMIT))
        self.assertTrue(np.all(arc.A_lo[~censA] == tA[~censA]))
        self.assertTrue(np.all(arc.A_hi[~censA] == tA[~censA]))

    def test_headline_pair_is_reversal(self):
        d = self.d
        A, B = "SBVA-sbva_cadical", "Kissat_MAB_prop"
        self.assertIn(A, d.solvers)
        self.assertIn(B, d.solvers)
        dec = d.truth_decision(A, B, 1.0)
        self.assertEqual(dec.kind, REVERSAL)
        # A 高预算更快（L 高预算为正）、B 低预算更快（U 低预算为负）
        self.assertGreater(dec.max_l, 0.0)
        self.assertLess(dec.min_u, 0.0)

    def test_par2_ranking_has_top_solver(self):
        ranked = self.d.rank_by_par2()
        self.assertEqual(len(ranked), self.d.n_solv)
        self.assertEqual(ranked[0][0], "SBVA-sbva_cadical")

    def test_find_reversal_pairs_nonempty(self):
        pairs = self.d.find_reversal_pairs(1.0, top_k=10)
        self.assertGreater(len(pairs), 0)
        for A, B, dec in pairs:
            self.assertEqual(dec.kind, REVERSAL)


class TestSat2024(unittest.TestCase):
    """SAT Competition 2024 适配器：独立数据集的泛化契约（空白分隔 meta + family）。"""

    @classmethod
    def setUpClass(cls):
        cls.d = Sat2023(
            main_csv=os.path.join(_DATA, "sc2024", "detailed_main.csv"),
            meta_csv=os.path.join(_DATA, "sc2024", "meta.csv"),
            limit=5000.0,
        )

    def test_shape_and_sentinel(self):
        d = self.d
        self.assertEqual(d.n_inst, 400)
        self.assertEqual(d.n_solv, 14)
        mid = (d.T > LIMIT) & (d.T < TIMEOUT_SENTINEL)
        self.assertFalse(mid.any())

    def test_meta_space_separated_and_family(self):
        d = self.d
        self.assertEqual(len(d.inst_names), 400)
        fam = d.families()
        self.assertEqual(len(fam), 400)
        # 家族标签非空且非单一值
        self.assertTrue(all(f != "" for f in fam))
        self.assertGreater(len(set(fam)), 1)

    def test_par2_winner(self):
        ranked = self.d.rank_by_par2()
        self.assertEqual(ranked[0][0], "kissat-sc2024")

    def test_headline_pair_is_reversal(self):
        d = self.d
        A, B = "hKis-bva", "Kissat_MAB_ESA"
        self.assertIn(A, d.solvers)
        self.assertIn(B, d.solvers)
        dec = d.truth_decision(A, B, 1.0)
        self.assertEqual(dec.kind, REVERSAL)
        self.assertGreater(dec.max_l, 0.0)
        self.assertLess(dec.min_u, 0.0)


if __name__ == "__main__":
    unittest.main()
