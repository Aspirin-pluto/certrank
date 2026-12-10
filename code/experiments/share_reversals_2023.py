# -*- coding: utf-8 -*-
"""Section 6.1 prevalence of sign reversal among the 2023 top ten.

Statistic used in the paper's paragraph on pair choice: for every pair among the
top ten solvers ranked by instances solved, compare the cumulative share of
instances solved at budget h, s_A(h) - s_B(h), on a dense grid of budgets (every
runtime breakpoint of the log plus 1 500 log-spaced points over [1 s, 5 000 s],
on the full 400-instance benchmark).  A pair reverses if the difference takes
both signs on the grid.  A reversal that clears two percentage points in each
direction has depth min(max s, -min s) in points.

Run: python experiments/share_reversals_2023.py
Writes code/results/share_reversals_2023.json
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "code" / "experiments"))

import real_hetero as rh  # noqa: E402

SENT = 10000.0
H = 5000.0


def main() -> None:
    data, names = rh.read_csv(rh.YEARS[2023][1])
    hashes = list(data)
    solved = {n: sum(1 for h in hashes if data[h][n] < SENT - 1e-6) for n in names}
    top = sorted(names, key=lambda n: (-solved[n], n))[:10]
    times = np.array([[min(data[h][n], H) for n in top] for h in hashes])  # 400 x 10
    grid = np.concatenate([np.unique(times), np.logspace(0, np.log10(H), 1500)])
    grid = np.clip(grid, 1.0, H)
    share = (times[None, :, :] <= grid[:, None, None]).mean(axis=1)  # budgets x solvers
    res = {"pairs": 0, "reversals": 0, "depths": []}
    for i, j in itertools.combinations(range(len(top)), 2):
        d = (share[:, i] - share[:, j]) * 100.0
        res["pairs"] += 1
        if d.min() < 0 < d.max():
            res["reversals"] += 1
            if d.max() >= 2.0 and -d.min() >= 2.0:
                res["depths"].append(float(min(d.max(), -d.min())))
    dep = sorted(res["depths"])
    out = {
        "top_ten": {n: solved[n] for n in top},
        "pairs": res["pairs"],
        "reversals": res["reversals"],
        "clearing_two_points": len(dep),
        "depth_median": float(np.median(dep)) if dep else None,
        "depth_min": dep[0] if dep else None,
    }
    dest = ROOT / "code" / "results" / "share_reversals_2023.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
