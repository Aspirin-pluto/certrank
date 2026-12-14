"""冒烟测试新增 baseline：2022 头条对上单场景。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import sys
import numpy as np

sys.path.insert(0, ".")
from certrank.sat2023 import Sat2023
from certrank.certify import truth_decision
from certrank.policies import (
    policy_cheapest, policy_random, policy_round_robin,
    policy_subsample_replay, policy_two_scan, run,
)

TIERS = np.asarray([10, 60, 600, 3600], dtype=float)
s = Sat2023(_CR_ROOT + "/data/raw/sc2022/results_main_detailed.csv",
            _CR_ROOT + "/data/raw/sc2022/bench_meta.csv")
A, B = "Kissat_MAB-HyWalk", "kissat_pre"
idx = np.random.default_rng(0).choice(s.n_inst, 80, replace=False)
rng = np.random.default_rng(0)
arc, tA, tB = s.make_archive(A, B, rng.choice(TIERS, 80), rng.choice(TIERS, 80), 22, idx=idx)
kind = truth_decision(tA, tB, arc.a, arc.H).kind
print("kind", kind)
for name, factory in {
    "cheapest": lambda: policy_cheapest,
    "expensive": lambda: policy_two_scan("desc"),
    "round_robin": lambda: policy_round_robin(),
    "subsample0.5": lambda: policy_subsample_replay(0.5),
    "random": lambda: policy_random,
}.items():
    res = run(factory(), arc, tA, tB, seed=1)
    print(f"{name:14s} cost={res.cost:5d} bill={res.total_cost:8.0f} err={res.decision.kind != kind}")
