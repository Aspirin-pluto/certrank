"""验证 oracle/贪心修复：2022 头条反转对上，greedy UB 应 ≤ cheapest，oracle ≤ cheapest。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import sys
import numpy as np

sys.path.insert(0, ".")
from certrank.sat2023 import Sat2023
from certrank.cover import k_star_reversal_lb, k_star_reversal_greedy
from certrank.certify import truth_decision
from certrank.policies import policy_cheapest, policy_oracle, run

TIERS = np.asarray([10, 60, 600, 3600], dtype=float)

s = Sat2023(_CR_ROOT + "/data/raw/sc2022/results_main_detailed.csv",
            _CR_ROOT + "/data/raw/sc2022/bench_meta.csv")
A, B = "Kissat_MAB-HyWalk", "kissat_pre"
tA, tB = s.true_time(A), s.true_time(B)
idx = np.random.default_rng(0).choice(s.n_inst, 80, replace=False)
rng = np.random.default_rng(0)
capsA = rng.choice(TIERS, size=80)
capsB = rng.choice(TIERS, size=80)
arc, tA2, tB2 = s.make_archive(A, B, capsA, capsB, 22, idx=idx)
kind = truth_decision(tA2, tB2, arc.a, arc.H).kind
print("kind", kind)
print("LB", k_star_reversal_lb(arc, tA2, tB2))
print("greedy UB", k_star_reversal_greedy(arc, tA2, tB2))
for name, pol in (("cheapest", policy_cheapest), ("oracle_cnt", policy_oracle)):
    res = run(pol, arc, tA2, tB2, seed=1)
    print(f"{name}: cost={res.cost} bill={res.total_cost} err={res.decision.kind != kind}")
