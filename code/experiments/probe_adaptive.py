# -*- coding: utf-8 -*-
"""快速对比 cheapest / adaptive / round_robin，看自适应策略能否压过便宜优先。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from certrank.sat2023 import Sat2023
from certrank.certify import REVERSAL
from certrank.cover import k_star_reversal_lb, k_star_reversal_ub_union
from certrank.policies import policy_cheapest, policy_adaptive, policy_round_robin, run

YEAR = sys.argv[1] if len(sys.argv) > 1 else "2022"
PAIR = {
    "2022": ("Kissat_MAB-HyWalk", "kissat_pre"),
    "2023": ("SBVA-sbva_cadical", "Kissat_MAB_prop"),
    "2024": ("hKis-bva", "Kissat_MAB_ESA"),
}[YEAR]
A, B = PAIR

if YEAR == "2023":
    d = Sat2023()
elif YEAR == "2022":
    d = Sat2023(main_csv=_CR_ROOT + "/data/raw/sc2022/results_main_detailed.csv",
                meta_csv=_CR_ROOT + "/data/raw/sc2022/bench_meta.csv", limit=5000.0)
else:
    d = Sat2023(main_csv=_CR_ROOT + "/data/raw/sc2024/detailed_main.csv",
                meta_csv=_CR_ROOT + "/data/raw/sc2024/meta.csv", limit=5000.0)

a = 1.0
n = 80
idx = np.random.default_rng(0).choice(d.n_inst, n, replace=False)
h = d.instance_hardness(exclude=(A, B))[idx]

pols = {
    "cheapest": policy_cheapest,
    "adaptive": policy_adaptive(h),
    "round_robin": policy_round_robin(),
}

acc = {k: {"n": [], "bill": [], "err": [], "ab": []} for k in pols}
for seed in range(10):
    rng = np.random.default_rng(seed)
    capsA = rng.choice(np.asarray([10.0, 60.0, 600.0, 3600.0]), size=n)
    capsB = rng.choice(np.asarray([10.0, 60.0, 600.0, 3600.0]), size=n)
    arc, ta, tb = d.make_archive(A, B, capsA, capsB, a, idx=idx)
    kstar_lb = k_star_reversal_lb(arc, ta, tb)
    kstar_ub = k_star_reversal_ub_union(arc, ta, tb)
    line = f"seed {seed}: k*∈[{kstar_lb},{kstar_ub}]"
    for name, p in pols.items():
        res = run(p, arc, ta, tb, seed=seed)
        acc[name]["n"].append(res.cost)
        acc[name]["bill"].append(res.total_cost)
        acc[name]["err"].append(0 if res.correct else 1)
        acc[name]["ab"].append(1 if res.decision.kind != REVERSAL else 0)
        line += f"  {name}={res.cost}/{res.total_cost:.0f}s"
    print(line)

print("\n平均（10 场景）：")
for k in pols:
    print(f"  {k:12s} 条数 {np.mean(acc[k]['n']):6.2f}  计费 {np.mean(acc[k]['bill']):9.1f}s  "
          f"错误 {sum(acc[k]['err'])}  弃权 {sum(acc[k]['ab'])}")
