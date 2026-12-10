# -*- coding: utf-8 -*-
"""扫描盲策略/离线最优缺口，找紧例子（最大比值）。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from certrank.archive import from_complete
from certrank.certify import REVERSAL, truth_decision
from certrank.cover import k_star_reversal_lb, k_star_reversal_ub_union
from certrank.policies import policy_cheapest, run


def ratio(k_l, k_u, k_neutral, t_easyA, t_easyB, t_hardA, t_hardB, cap=10.0, H=100.0):
    """easy: tA=t_easyA,tB=t_easyB（A 快）；hard: tA=t_hardA,tB=t_hardB（B 快）；
    neutral: tA=tB=15（无分歧）。全部 cap=10 截断。"""
    tA = np.concatenate([np.full(k_l, t_easyA), np.full(k_u, t_hardA), np.full(k_neutral, 15.0)])
    tB = np.concatenate([np.full(k_l, t_easyB), np.full(k_u, t_hardB), np.full(k_neutral, 15.0)])
    n = len(tA)
    capsA = np.full(n, cap); capsB = np.full(n, cap)
    # neutral 排前（最坏排序）
    order = np.concatenate([np.arange(k_l + k_u, n), np.arange(0, k_l + k_u)])
    tA = tA[order]; tB = tB[order]
    arc = from_complete(tA, tB, capsA, capsB, 1.0, H)
    truth = truth_decision(tA, tB, 1.0, H)
    if truth.kind != REVERSAL:
        return None
    lb = k_star_reversal_lb(arc, tA, tB)
    ub = k_star_reversal_ub_union(arc, tA, tB)
    res = run(policy_cheapest, arc, tA, tB, seed=0)
    return res.cost / ub  # 上界=k*（与 lb 重合时精确）


best = []
for k_l, k_u in [(4, 4), (8, 8), (12, 12)]:
    for k_n in [0, 4, 8, 16]:
        for easyB, hardA in [(12, 30), (15, 30), (20, 40), (50, 60)]:
            r = ratio(k_l, k_u, k_n, 11.0, easyB, hardA, 20.0)
            if r is not None:
                best.append((r, k_l, k_u, k_n, easyB, hardA))

best.sort(reverse=True)
print("最大缺口（cheapest / k* 上界，降序）：")
for r, k_l, k_u, k_n, easyB, hardA in best[:12]:
    print(f"  ratio={r:.3f}  k_l={k_l} k_u={k_u} neutral={k_n} easyB={easyB} hardA={hardA}")
