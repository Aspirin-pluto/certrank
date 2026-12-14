# -*- coding: utf-8 -*-
"""验证新的结构化族与定理：k* = m+N+q，盲策略最坏 m+2N+q。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from certrank.archive import from_complete
from certrank.cover import k_star_reversal_lb, k_star_reversal_ub_union
from certrank.certify import certify, truth_decision


def family(m, N, H=100.0, c=10.0, a=1.0):
    tA = np.array([1.0] * m + [30.0] * m + [30.0] * N)
    tB = np.array([2.0] * m + [20.0] * m + [100.0] * N)
    capA = np.array([H] * m + [c] * (m + N))
    capB = np.array([H] * m + [c] * (m + N))
    return from_complete(tA, tB, capA, capB, a, H), tA, tB


def blind_adversary(m, N):
    """A 先全查；B 上先给出 N 个 100（噪声），再给 20（难）。"""
    arc, tA, tB = family(m, N)
    n = arc.n
    hidden = list(range(m, n))          # censored 的实例
    spent = 0
    for i in hidden:                    # 所有 A 记录
        arc = arc.reveal(i, "A", tA[i]); spent += 1
        if certify(arc).kind in ("A_wins_all_budgets", "B_wins_all_budgets", "sign_reversal"):
            return spent
    noise = hidden[:N]                  # 前 N 个 B 当作噪声（100）
    hard = hidden[N:]
    for i in noise:
        arc = arc.reveal(i, "B", 100.0); spent += 1
        if certify(arc).kind == "sign_reversal":
            return spent
    for i in hard:
        arc = arc.reveal(i, "B", 20.0); spent += 1
        if certify(arc).kind == "sign_reversal":
            return spent
    return None


for m, N in ((4, 4), (4, 16), (9, 32), (4, 64)):
    arc, tA, tB = family(m, N)
    q = m // 10 + 1
    lb = k_star_reversal_lb(arc, tA, tB)
    ub = k_star_reversal_ub_union(arc, tA, tB)
    blind = blind_adversary(m, N)
    print("m=%2d N=%3d q=%d  LB=%3s UB=%3s  pred k*=%3d   blind=%3s pred=%3d  ratio=%.3f"
          % (m, N, q, lb, ub, m + N + q, blind, m + 2 * N + q,
             (blind or 0) / (m + N + q)))
