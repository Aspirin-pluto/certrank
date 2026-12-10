"""Re-run the union-bound tightness experiment behind Section 6.7.

Random reversal archives with at most ten censored records (brute force over
subsets is available).  Compares

    exact = k*_reversal        (brute force, with the corrected coverage)
    ub    = |S_L union S_U|    (the union of the two single-side optimal sets)
    lb    = max(k_L, k_U)      (the two single-side exact values)

and reports the aggregate the paper quotes, plus a per-m CSV.
"""
import csv
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from certrank.archive import from_complete                      # noqa: E402
from certrank.certify import REVERSAL, truth_decision       # noqa: E402
from certrank.cover import (k_star_reversal_bruteforce,         # noqa: E402
                            k_star_reversal_lb,
                            k_star_reversal_ub_union)

H = 100.0
A = 1.0


def one(rng):
    n = rng.randint(3, 12)
    vals = [1, 2, 3, 5, 10, 15, 20, 30, 40, 60]
    caps = [1, 2, 3, 5, 10, 20, 40, 60, 100]
    tA = [float(rng.choice(vals)) for _ in range(n)]
    tB = [float(rng.choice(vals)) for _ in range(n)]
    cA = [float(rng.choice(caps)) for _ in range(n)]
    cB = [float(rng.choice(caps)) for _ in range(n)]
    arc = from_complete(tA, tB, cA, cB, A, H)
    if truth_decision(tA, tB, A, H).kind != REVERSAL:
        return None
    if len(arc.censored()) > 10:
        return None
    exact = k_star_reversal_bruteforce(arc, np.asarray(tA), np.asarray(tB))
    if exact is None:
        return None
    lb = k_star_reversal_lb(arc, np.asarray(tA), np.asarray(tB))
    ub = k_star_reversal_ub_union(arc, np.asarray(tA), np.asarray(tB))
    return len(arc.censored()), exact, ub, lb


def main(n_archives=3000, seed=20261211):
    rng = random.Random(seed)
    rows = []
    tries = 0
    while len(rows) < n_archives and tries < 400000:
        tries += 1
        r = one(rng)
        if r is not None:
            rows.append(r)

    agg = {}
    for m, e, u, l in rows:
        c, h, ov, sl = agg.get(m, (0, 0, 0, 0))
        agg[m] = (c + 1, h + int(u == e), max(ov, u - e), max(sl, e - l))

    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "..", "results", "union_tightness_v2.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["m", "archives", "ub_equals_exact", "max_overhang", "max_lb_slack"])
        for m in sorted(agg):
            w.writerow([m] + list(agg[m]))

    total = len(rows)
    hit = sum(1 for _, e, u, _ in rows if u == e)
    print(f"archives={total} tries={tries}")
    print(f"ub==exact: {hit}/{total} = {100.0 * hit / total:.1f}%")
    print(f"max overhang={max(u - e for _, e, u, _ in rows)}"
          f"  max lb slack={max(e - l for _, e, _, l in rows)}")
    for m in sorted(agg):
        c, h, ov, sl = agg[m]
        print(f"  m={m:2d} n={c:4d} hit={h:4d} ({100.0 * h / c:5.1f}%) "
              f"overhang<={ov} lb_slack<={sl}")


if __name__ == "__main__":
    main()
