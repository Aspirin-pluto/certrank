# -*- coding: utf-8 -*-
"""Second domain: 0-1 MIP instances solved by two real HiGHS configurations.

Instances are random multidimensional knapsacks, generated with a fixed seed so
the whole domain is reproducible.  A "solver" is a HiGHS configuration; a run is
censored when it hits the cap without proving optimality.  Time is wall-clock
seconds measured inside the process, and the harness constant measured in
Appendix A.7 is added when a re-verification is priced.
"""

from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import os
import sys
import time

SITE = str(ROOT / "_site")
if os.path.isdir(SITE):
    sys.path.insert(0, SITE)
    os.environ["PATH"] = SITE + os.pathsep + os.environ.get("PATH", "")

import numpy as np                      # noqa: E402

try:                                    # noqa: E402
    import highspy
except ImportError as exc:              # pragma: no cover
    raise SystemExit(
        "the MIP calibration needs highspy: "
        "pip install -r requirements-extra.txt (" + str(exc) + ")"
    )

OUT = str(ROOT / "data/raw/mip")
os.makedirs(OUT, exist_ok=True)


def make_knapsack(seed, n_items=60, n_dims=2):
    rng = np.random.default_rng(seed)
    profit = rng.integers(10, 100, size=n_items).astype(float)
    weights = rng.integers(5, 50, size=(n_dims, n_items)).astype(float)
    cap = weights.sum(axis=1) * 0.45
    return profit, weights, cap


def solve(profit, weights, cap, config, time_limit, seed=0):
    """Return (status, seconds). status is 'optimal' or 'timeout'."""
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("time_limit", float(time_limit))
    h.setOptionValue("random_seed", int(seed))
    for k, v in config.items():
        h.setOptionValue(k, v)
    inf = highspy.kHighsInf
    n = len(profit)
    h.addVars(n, np.zeros(n, dtype=float), np.ones(n, dtype=float))
    h.changeColsCost(n, np.arange(n, dtype=np.int32), profit)
    h.changeColsIntegrality(n, np.arange(n, dtype=np.int32),
                            np.array([highspy.HighsVarType.kInteger] * n))
    num = np.array([len(profit)], dtype=np.int32)
    start = np.array([0], dtype=np.int32)
    index = np.arange(n, dtype=np.int32)
    for row in range(weights.shape[0]):
        h.addRow(-inf, float(cap[row]), len(profit), index,
                 weights[row].astype(float))
    t0 = time.perf_counter()
    h.run()
    wall = time.perf_counter() - t0
    status = h.getModelStatus()
    ok = status == highspy.HighsModelStatus.kOptimal
    return ("optimal" if ok else "timeout"), wall


CONFIGS = {
    "default": {},
    "noheur": {"mip_heuristic_effort": 0.0, "presolve": "off"},
}


def main():
    for n_items in (40, 80, 120):
        for seed in (1, 2):
            p, w, c = make_knapsack(seed, n_items)
            for name, cfg in CONFIGS.items():
                st, sec = solve(p, w, c, cfg, time_limit=20.0)
                print(f"n={n_items:3d} seed={seed} {name:8s} {st:8s} {sec:7.3f}s")


if __name__ == "__main__":
    main()
