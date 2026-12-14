"""调试 subsample_replay：2022 头条对，打印最终 decision kind。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import sys
import numpy as np

sys.path.insert(0, ".")
from certrank.sat2023 import Sat2023
from certrank.certify import truth_decision, certify
from certrank.cover import items_of, full_replay_cost
from certrank.policies import policy_subsample_replay, run

TIERS = np.asarray([10, 60, 600, 3600], dtype=float)
s = Sat2023(_CR_ROOT + "/data/raw/sc2022/results_main_detailed.csv",
            _CR_ROOT + "/data/raw/sc2022/bench_meta.csv")
A, B = "Kissat_MAB-HyWalk", "kissat_pre"
idx = np.random.default_rng(0).choice(s.n_inst, 80, replace=False)
rng = np.random.default_rng(0)
arc, tA, tB = s.make_archive(A, B, rng.choice(TIERS, 80), rng.choice(TIERS, 80), 22, idx=idx)
kind = truth_decision(tA, tB, arc.a, arc.H).kind
print("truth kind:", kind, "truth_decision:", truth_decision(tA, tB, arc.a, arc.H))
res = run(policy_subsample_replay(0.5), arc, tA, tB, seed=1)
print("decision kind:", res.decision.kind, "cost:", res.cost, "bill:", res.total_cost)
print("run.truth kind:", res.truth.kind)
print("bought:", [(it.i, it.solver) for it in res.bought])
