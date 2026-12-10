# -*- coding: utf-8 -*-
"""盲策略下界（price of blindness）的紧例子测试。

结构（全部 cap=10, H=100, a=1）：
- easy（已解出，A 快）: tA=1, tB=2 —— 正 L（A 低预算小胜），0 条即满足 L 侧
- hard（截断，B 快）:  tA=30, tB=20 —— 需补 A+B 才现出负 U（B 中预算大胜）
- noise（截断，双超时）: tA=30, tB=100 —— 与 hard 的 A 侧相同（tA=30），补 A 无法区分

关键不可区分性：hard 与 noise 的 tA 都等于 30，补 A 侧都得到 30，盲策略无法分辨；
只有补 B 侧才暴露（hard=20, noise=100）。故盲策略为找到 ⌊m/10⌋+1 个真 hard，
不得不在 noise 上浪费 B 侧补查。

精确公式（严格证明见 results/盲策略下界_严格证明.md）：
  k*            = m + N + ⌊m/10⌋ + 1        （离线最优，A 侧补满 + 最少 hard-B）
  盲策略下界     = m + 2N + ⌊m/10⌋ + 1      （A 侧先查策略恰好达到，因子 2 紧）
"""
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
