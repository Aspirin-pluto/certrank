# -*- coding: utf-8 -*-
"""Section 6.1 prevalence of sign reversal among the top ten 2023 solvers.

Definition used in the paper: rank the solvers by the number of instances solved
(runtime below the 10 000 sentinel); for every pair among the top ten compute the
mean capped runtime difference D(h) = mean(min(tA,h) - min(tB,h)) at the two ends
of the window, h = 1 and h = 5 000, over the full 400 instances; the pair
reverses if D(1) and D(5000) have opposite signs.  The depth of a reversal is the
smaller of |D(1)| and |D(5000)| in percentage points of the horizon.

Run: python experiments/reversal_pairs_2023.py
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "code" / "experiments"))

import real_hetero as rh  # noqa: E402

SENT = 10000.0
H = 5000.0


def load():
    data, names = rh.read_csv(rh.YEARS[2023][1])
    return data, names


def main() -> None:
    data, names = load()
    solved = {n: sum(1 for h in data if data[h][n] < SENT - 1e-6) for n in names}
    top = sorted(names, key=lambda n: (-solved[n], n))[:10]
    print("top ten by instances solved:", [(n, solved[n]) for n in top])
    pairs = list(itertools.combinations(top, 2))
    rev, depths = 0, []
    for a, b in pairs:
        d1 = float(np.mean([min(data[h][a], 1.0) - min(data[h][b], 1.0) for h in data]))
        d5 = float(np.mean([min(data[h][a], H) - min(data[h][b], H) for h in data]))
        if d1 * d5 < 0:
            rev += 1
            depths.append(min(abs(d1), abs(d5)) / H * 100.0)
    depths.sort()
    print("pairs", len(pairs), "reversals", rev)
    if depths:
        print("depth pp: median %.2f min %.2f max %.2f" % (np.median(depths), depths[0], depths[-1]))
        over = sum(1 for d in depths if d >= 2.0)
        print("depth >= 2 pp:", over)


if __name__ == "__main__":
    main()
