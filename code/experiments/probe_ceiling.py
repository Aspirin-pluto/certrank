"""探测真实数据上「反转最少补查」的天花板：下界 / 贪心上界(修复后) / 事后最优 / 便宜优先。

修复了贪心与事后最优的缺口目标（一侧达标后 min 恒 0 的退化）后，重新测量：
便宜优先离真正的 k* 还有多远。
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from certrank import (  # noqa: E402
    k_star_reversal_lb,
    k_star_reversal_ub_union,
    policy_cheapest,
    policy_oracle,
    policy_oracle_density,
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
        print(f"{'seed':>5}{'LB':>8}{'贪心UB':>9}{'oracle条':>9}{'oracle_bill条':>13}{'便宜条':>8}{'便宜bill':>10}")
        for seed in range(3):
            rng = np.random.default_rng(seed)
            capsA = rng.choice(np.asarray(tiers, float), size=80)
            capsB = rng.choice(np.asarray(tiers, float), size=80)
            arc, tA, tB = d.make_archive(A, B, capsA, capsB, 1.0, idx=idx)
            truth = truth_decision(tA, tB, a=arc.a, H=arc.H)
            lb = k_star_reversal_lb(arc, tA, tB)
            ub = k_star_reversal_ub_union(arc, tA, tB)
            m = len(items_of(arc))
            oc = run(policy_oracle, arc, tA, tB, seed=seed)
            ob = run(policy_oracle_density, arc, tA, tB, seed=seed)
            ch = run(policy_cheapest, arc, tA, tB, seed=seed)
            print(f"{seed:>5}{lb:>8}{ub:>9}{oc.cost:>9}{ob.cost:>13}"
                  f"{ch.cost:>8}{ch.total_cost:>10.0f}")


if __name__ == "__main__":
    main()
