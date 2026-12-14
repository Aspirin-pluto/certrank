"""探测真实数据上反转认证的「条数最优 k*」与「计费最优 bill*」的天花板。

结论要点：
- 并集上界 = 下界（k* 精确确定，因两侧最优集合高度重叠）；
- 便宜优先的条数缺口 vs 计费缺口分别有多大。
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from certrank import (  # noqa: E402
    k_star_reversal_lb,
    k_star_reversal_ub_union,
    k_star_side_l_items,
    k_star_side_u_items,
    policy_cheapest,
    run,
    truth_decision,
)
from certrank.cover import items_of, full_replay_cost, record_cost  # noqa: E402
from certrank.sat2023 import Sat2023  # noqa: E402


def _load(year):
    _data = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "data", "raw")
    if year == "2023":
        return Sat2023()
    if year == "2022":
        return Sat2023(
            main_csv=os.path.join(_data, "sc2022", "results_main_detailed.csv"),
            meta_csv=os.path.join(_data, "sc2022", "bench_meta.csv"),
            limit=5000.0,
        )
    return Sat2023(
        main_csv=os.path.join(_data, "sc2024", "detailed_main.csv"),
        meta_csv=os.path.join(_data, "sc2024", "meta.csv"),
        limit=5000.0,
    )


def main():
    pairs = [
        ("2022", "Kissat_MAB-HyWalk", "kissat_pre"),
        ("2023", "SBVA-sbva_cadical", "Kissat_MAB_prop"),
        ("2024", "hKis-bva", "Kissat_MAB_ESA"),
    ]
    tiers = [10, 60, 600, 3600]
    for year, A, B in pairs:
        d = _load(year)
        idx = np.random.default_rng(0).choice(d.n_inst, 80, replace=False)
        print(f"\n===== SAT {year} : {A} vs {B} =====")
        print(f"{'seed':>4}{'k*条':>6}{'并集bill':>10}{'便宜条':>7}{'便宜bill':>10}"
              f"{'全重跑bill':>12}{'便宜省%':>9}{'bill下界':>9}")
        for seed in range(3):
            rng = np.random.default_rng(seed)
            capsA = rng.choice(np.asarray(tiers, float), size=80)
            capsB = rng.choice(np.asarray(tiers, float), size=80)
            arc, tA, tB = d.make_archive(A, B, capsA, capsB, 1.0, idx=idx)
            kstar = k_star_reversal_ub_union(arc, tA, tB)
            sL = k_star_side_l_items(arc, tA, tB)
            sU = k_star_side_u_items(arc, tA, tB)
            union = {it.key() for it in sL} | {it.key() for it in sU}
            union_bill = sum(record_cost(arc, it) for it in items_of(arc) if it.key() in union)
            ch = run(policy_cheapest, arc, tA, tB, seed=seed)
            replay = full_replay_cost(arc)
            # bill 下界：任意 k* 条可行集合的 bill 都不小于全体记录里最便宜的 k* 条之和
            allcaps = sorted(record_cost(arc, it) for it in items_of(arc))
            bill_lb = sum(allcaps[:kstar]) if kstar else 0.0
            print(f"{seed:>4}{kstar:>6}{union_bill:>10.0f}{ch.cost:>7}"
                  f"{ch.total_cost:>10.0f}{replay:>12.0f}"
                  f"{(1 - ch.total_cost / replay) * 100:>8.1f}%{bill_lb:>9.0f}")


if __name__ == "__main__":
    main()
