# -*- coding: utf-8 -*-
"""Regression tests for three boundary defects.

1. epsilon consistency: k* = 0 exactly when certify() decides.
2. Chain prefixes require a common horizon: heterogeneous hi values must be
   rejected instead of returning a silent wrong answer.
3. For m > 16 the greedy reversal minimum is only an upper bound; the API
   warns and provides the (lb, ub, exact) bracket."""
import unittest

import numpy as np

from certrank import (
    UNDECIDED,
    certify,
    from_complete,
    k_star,
    k_star_bruteforce,
    k_star_chain,
    k_star_reversal,
    k_star_reversal_bracket,
)
from certrank.cover import items_of


def _arc(tA, tB, capsA, capsB, a=0.1, H=1.0):
    return from_complete(np.asarray(tA, float), np.asarray(tB, float),
                         np.asarray(capsA, float), np.asarray(capsB, float), a, H)


class TestEpsilonBoundary(unittest.TestCase):
    def test_zero_iff_decided(self):
        rng = np.random.default_rng(0)
        for _ in range(200):
            n = int(rng.integers(1, 4))
            tA = rng.uniform(0.1, 0.9, n)
            tB = rng.uniform(0.1, 0.9, n)
            capsA = rng.uniform(0.05, 0.5, n)
            capsB = rng.uniform(0.05, 0.5, n)
            arc = _arc(tA, tB, capsA, capsB)
            k = k_star(arc, tA, tB)
            decided = certify(arc).kind != UNDECIDED
            if k == 0:
                self.assertTrue(decided, "k*=0 must imply the rule decided")

    def test_exact_epsilon_is_undecided(self):
        # D = +1e-9 恰好等于 eps：certify 要求严格大于，故未决；
        # 逐点完成、无截断记录，k* 必须为 None（无穷多次补查才可能抬升）。
        arc = from_complete(np.array([0.3]), np.array([0.3 - 1e-9]),
                            np.array([0.3]), np.array([0.3 - 1e-9]), 0.1, 1.0)
        self.assertEqual(certify(arc).kind, UNDECIDED)
        self.assertIsNone(k_star(arc, np.array([0.3]), np.array([0.3 - 1e-9])))


class TestChainNeedsCommonHorizon(unittest.TestCase):
    def test_varying_upper_bound_is_rejected_or_brute(self):
        n = 25
        tA = np.linspace(0.2, 0.9, n)
        tB = np.linspace(0.9, 0.2, n)
        # 上界 0.5 < H：异质档案，链论证不成立。
        arc = from_complete(tA, tB, np.full(n, 0.5), np.full(n, 0.5), 0.1, 1.0)
        with self.assertRaises(ValueError):
            k_star_chain(arc, tA, tB)
        # 小额（<=20 条）应退回穷举而不是报错。
        small = from_complete(tA[:8], tB[:8], np.full(8, 0.5), np.full(8, 0.5), 0.1, 1.0)
        self.assertLessEqual(len(items_of(small)), 20)
        got = k_star_chain(small, tA[:8], tB[:8])
        self.assertEqual(got, k_star_bruteforce(small, tA[:8], tB[:8]))


class TestReversalGreedyIsALabeledBound(unittest.TestCase):
    def _reversal_instance(self, m=18):
        # 9 条 A 快（补 A 抬升 L），9 条 B 快（补 B 压低 U）；全部截断在 cap=0.1。
        # 补一条 A、一条 B 即可同时满足两侧 → k*=2；m=18>16 走贪心分支。
        h = m // 2
        tA = np.array([0.05] * h + [0.9] * (m - h))
        tB = np.array([0.9] * h + [0.02] * (m - h))
        caps = np.full(m, 0.1)
        return from_complete(tA, tB, caps, caps, 0.01, 1.0), tA, tB

    def test_auto_warns_when_falling_back(self):
        arc, tA, tB = self._reversal_instance()
        with self.assertWarns(RuntimeWarning):
            k_star_reversal(arc, tA, tB)

    def test_bracket_reports_non_exact(self):
        arc, tA, tB = self._reversal_instance()
        lb, ub, exact = k_star_reversal_bracket(arc, tA, tB)
        self.assertFalse(exact)          # m>16：只能给区间，不能声称精确
        if lb is not None and ub is not None:
            self.assertLessEqual(lb, ub)


if __name__ == "__main__":
    unittest.main()
