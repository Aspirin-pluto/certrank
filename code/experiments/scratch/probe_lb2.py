# -*- coding: utf-8 -*-
"""混合 已解出 + 截断 的紧例子（正确反转结构）：
- 已解出 easy（A 快）: tA=1, tB=2 —— 提供正 L（A 在低预算小胜）
- 截断 hard（B 快）:   tA=30, tB=20 —— 揭示后提供负 U（B 在中预算大胜）
- 截断 noise（双超时）: tA=100, tB=100 —— 揭示几乎无信号
全部 cap=10 截断（hard/noise 不可区分）。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from certrank.archive import from_complete
from certrank.certify import REVERSAL, truth_decision
from certrank.cover import k_star_reversal_lb, k_star_reversal_ub_union
from certrank.policies import policy_cheapest, run


def build(n_easy, n_hard, n_noise, cap=10.0, H=100.0):
    tA = np.concatenate([np.full(n_easy, 1.0), np.full(n_hard, 30.0), np.full(n_noise, 100.0)])
    tB = np.concatenate([np.full(n_easy, 2.0), np.full(n_hard, 20.0), np.full(n_noise, 100.0)])
    n = len(tA)
    capsA = np.full(n, cap); capsB = np.full(n, cap)
    # noise 排最前（最坏：盲策略先揭示无信号），hard 其次，easy 已解出不用揭示
    order = np.concatenate([
        np.arange(n_easy + n_hard, n),       # noise
        np.arange(n_easy, n_easy + n_hard),  # hard
        np.arange(0, n_easy),                # easy
    ])
    tA = tA[order]; tB = tB[order]
    arc = from_complete(tA, tB, capsA, capsB, 1.0, H)
    return arc, tA, tB


def show(n_easy, n_hard, n_noise, label):
    arc, tA, tB = build(n_easy, n_hard, n_noise)
    truth = truth_decision(tA, tB, 1.0, 100.0)
    lb = k_star_reversal_lb(arc, tA, tB)
    ub = k_star_reversal_ub_union(arc, tA, tB)
    res = run(policy_cheapest, arc, tA, tB, seed=0)
    print(f"{label}: easy={n_easy} hard={n_hard} noise={n_noise}  "
          f"truth={truth.kind}  k*∈[{lb},{ub}]  cheapest={res.cost}条  correct={res.correct}")


if __name__ == "__main__":
    show(4, 4, 0, "无noise")
    show(4, 4, 4, "1:1")
    show(4, 4, 8, "1:2")
    show(8, 8, 8, "8:8:8")
    show(8, 8, 16, "8:8:16")
