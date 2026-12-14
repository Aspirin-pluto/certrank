# -*- coding: utf-8 -*-
"""Tight examples for the price-of-blindness lower bound.

Structure (all cap=10, H=100, a=1):
- easy (solved, A faster): tA=1, tB=2 gives positive L at low budgets and
  needs zero records on the L side;
- hard (censored, B faster): tA=30, tB=20; revealing both sides exposes a
  strongly negative U at intermediate budgets;
- noise (censored, both slow): tA=30, tB=100; identical to hard on the A side
  (tA=30), so revealing A cannot separate them.

Only the B side separates hard from noise, and a blind policy searching for
the floor(m/10)+1 hard rows must waste B-side queries on noise rows. With m
easy rows, N hard rows and N noise rows:
  k*          = m + N + floor(m/10) + 1
  blind lower = m + 2N + floor(m/10) + 1,
and the A-first policy meets the bound, giving a tight factor of two."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import unittest
import numpy as np
from certrank.archive import from_complete
from certrank.certify import REVERSAL, truth_decision
from certrank.cover import k_star_reversal_lb, k_star_reversal_ub_union
from certrank.policies import run


def _build(m, N, cap=10.0, H=100.0):
    # easy(已解出): tA=1,tB=2 ; hard(截断): tA=30,tB=20 ; noise(截断): tA=30,tB=100
    tA = np.concatenate([np.full(m, 1.0), np.full(m, 30.0), np.full(N, 30.0)])
    tB = np.concatenate([np.full(m, 2.0), np.full(m, 20.0), np.full(N, 100.0)])
    n = len(tA)
    # 最坏排列：noise 在前、hard 居中、easy 在后（截断记录档案完全相同）
    order = np.concatenate([np.arange(2 * m, n), np.arange(m, 2 * m), np.arange(0, m)])
    tA = tA[order]; tB = tB[order]
    arc = from_complete(tA, tB, np.full(n, cap), np.full(n, cap), 1.0, H)
    return arc, tA, tB


def _kstar(m, N):
    return m + N + m // 10 + 1


def _blind_lb(m, N):
    return m + 2 * N + m // 10 + 1


def _A_then_B_scan(arc, its, rng, tA=None, tB=None):
    """盲策略紧界见证：先补满 A 侧、再按序补 B 侧（最坏排列下恰达下界）。"""
    As = [it for it in its if it.solver == "A"]
    if As:
        return min(As, key=lambda it: it.i)
    return min(its, key=lambda it: it.i)


class TestBlindLowerBound(unittest.TestCase):
    def test_reversal_and_exact_kstar(self):
        arc, tA, tB = _build(4, 4)
        self.assertEqual(truth_decision(tA, tB, 1.0, 100.0).kind, REVERSAL)
        lb = k_star_reversal_lb(arc, tA, tB)
        ub = k_star_reversal_ub_union(arc, tA, tB)
        self.assertEqual(lb, ub)  # 下界=上界=精确 k*
        self.assertEqual(ub, _kstar(4, 4))

    def test_kstar_formula(self):
        for N in (4, 16, 64):
            arc, tA, tB = _build(4, N)
            lb = k_star_reversal_lb(arc, tA, tB)
            ub = k_star_reversal_ub_union(arc, tA, tB)
            self.assertEqual(lb, ub)
            self.assertEqual(ub, _kstar(4, N))

    def test_blind_lower_bound_is_tight(self):
        # A 侧先查策略恰好达到盲策略下界 m+2N+⌊m/10⌋+1
        for N in (4, 16, 64):
            arc, tA, tB = _build(4, N)
            r = run(_A_then_B_scan, arc, tA, tB, seed=0)
            self.assertTrue(r.correct)
            self.assertEqual(r.cost, _blind_lb(4, N))

    def test_ratio_grows_to_two(self):
        ratios = []
        for N in (4, 16, 64):
            arc, tA, tB = _build(4, N)
            k = k_star_reversal_ub_union(arc, tA, tB)
            r = run(_A_then_B_scan, arc, tA, tB, seed=0)
            ratios.append(r.cost / k)
        self.assertLess(ratios[0], ratios[1])
        self.assertLess(ratios[1], ratios[2])
        self.assertGreater(ratios[2], 1.8)
        # 精确比值 = (m+2N+⌊m/10⌋+1)/(m+N+⌊m/10⌋+1)
        self.assertAlmostEqual(ratios[2], _blind_lb(4, 64) / _kstar(4, 64), places=9)


if __name__ == "__main__":
    unittest.main()
