# -*- coding: utf-8 -*-
"""构造「盲策略下界」的紧例子：同一成本档内信息记录与无信息记录不可区分，
盲策略最坏需全部揭示，离线最优只揭示信息记录。数值验证 ≥2× 缺口。

反转结构（全部 cap=10 截断，揭示前区间同为 [10,H]^2）：
- easy（A 快）: tA=11, tB=12 —— 推高 L（A 在低预算小胜）
- hard（B 快）: tA=30, tB=20 —— 拉低 U（B 在中预算大胜）
- neutral:     tA=15, tB=15 —— 无分歧（仅移除拖拽）
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from certrank.archive import from_complete
from certrank.certify import REVERSAL, certify, truth_decision
from certrank.cover import k_star_reversal_lb, k_star_reversal_ub_union
from certrank.policies import policy_cheapest, run


def build(k_l, k_u, k_neutral, cap=10.0, H=100.0, a=1.0, neutral_first=True):
    tA = np.concatenate([np.full(k_l, 11.0), np.full(k_u, 30.0), np.full(k_neutral, 15.0)])
    tB = np.concatenate([np.full(k_l, 12.0), np.full(k_u, 20.0), np.full(k_neutral, 15.0)])
    n = len(tA)
    capsA = np.full(n, cap)
    capsB = np.full(n, cap)
    if neutral_first:
        order = np.concatenate([np.arange(k_l + k_u, n), np.arange(0, k_l + k_u)])
        tA = tA[order]; tB = tB[order]
    arc = from_complete(tA, tB, capsA, capsB, a, H)
    return arc, tA, tB


def show(k_l, k_u, k_neutral, label):
    arc, tA, tB = build(k_l, k_u, k_neutral)
    truth = truth_decision(tA, tB, 1.0, 100.0)
    lb = k_star_reversal_lb(arc, tA, tB)
    ub = k_star_reversal_ub_union(arc, tA, tB)
    res = run(policy_cheapest, arc, tA, tB, seed=0)
    print(f"{label}: k_l={k_l} k_u={k_u} neutral={k_neutral}  "
          f"truth={truth.kind}  k*∈[{lb},{ub}]  cheapest={res.cost}条  correct={res.correct}")


if __name__ == "__main__":
    show(4, 4, 0, "基线(无neutral)")
    show(4, 4, 8, "1:1 neutral")
    show(4, 4, 16, "1:2 neutral")
    show(8, 8, 8, "8:8:8")
    show(8, 8, 16, "8:8:16")
