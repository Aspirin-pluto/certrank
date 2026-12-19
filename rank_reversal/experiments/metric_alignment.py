"""Compare strict reversals on the six-budget grid and the full window."""
from pathlib import Path
from itertools import combinations
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from audit import load, S, H  # noqa: E402
import sc2021  # noqa: E402

BUDGETS = [30, 60, 100, 300, 1000, 5000]
YEARS = [2021, 2022, 2023, 2024]
START = 30 * S


def load_year(year):
    if year == 2021:
        return sc2021.load_main()
    return load(year)


def scores(W, h):
    cap = h * S
    # Exact totals in ticks preserve ties and strict signs (same denominator).
    mean = np.minimum(W, cap).sum(axis=0)
    par2 = np.where(W <= cap, W, 2 * cap).sum(axis=0)
    solved = (W <= cap).sum(axis=0)
    return mean, par2, solved


def strict_sign(a, b, higher_better=False):
    return int(np.sign(b - a if higher_better else a - b))


def pair_reversals(by_h, higher_better=False):
    n = by_h[BUDGETS[0]].shape[0]
    count = 0
    for i, j in combinations(range(n), 2):
        signs = {strict_sign(by_h[h][i], by_h[h][j], higher_better)
                 for h in BUDGETS}
        signs.discard(0)
        if len(signs) > 1:
            count += 1
    return count


def budget_points(W):
    """Distinct closed-window boundaries and record times in ticks."""
    x = W[(W >= START) & (W <= H)]
    return np.unique(np.concatenate(([START, H], x))).astype(np.int64)


def score_curves(W, pts, metric, side="right"):
    """Integer totals or counts. 'left' excludes every solve at the event."""
    A = np.sort(W, axis=0)
    nrow, ncol = W.shape
    P = np.concatenate(
        [np.zeros((1, ncol), dtype=np.int64), np.cumsum(A, axis=0)], axis=0)
    out = np.empty((ncol, len(pts)), dtype=np.int64)
    for col in range(ncol):
        idx = np.searchsorted(A[:, col], pts, side=side)
        pref = P[idx, col]
        if metric == "mean":
            out[col] = (pref + (nrow - idx) * pts)
        elif metric == "par2":
            out[col] = (pref + 2 * (nrow - idx) * pts)
        elif metric == "solved":
            out[col] = idx
        else:
            raise ValueError(metric)
    return out


def continuous_reversals(W, higher=False):
    """Pairwise reversals over the continuous window [30, 5000] seconds.

    A reversal is a pair with both a strictly positive and a strictly
    negative difference at two budgets in the window.  With higher=True the
    score is negated, so larger solved counts are treated as better.
    """
    pts = budget_points(W)
    n = W.shape[1]
    counts = {}
    for metric in ("mean", "par2", "solved"):
        sc = score_curves(W, pts, metric)
        # A strict sign at a left limit persists just inside the interval.
        # A zero limit alone is never a strict witness. No exterior limit at START.
        if metric == "par2":
            sc = np.concatenate((sc, score_curves(W, pts[1:], metric, "left")), axis=1)
        if higher and metric == "solved":
            sc = -sc
        count = 0
        for i, j in combinations(range(n), 2):
            d = sc[i] - sc[j]
            if d.max() > 0 and d.min() < 0:
                count += 1
        counts[metric] = count
    return counts, len(pts)

def main():
    out = {}
    for y in YEARS:
        keys, names, W = load_year(y)
        n = len(names)
        by_metric = {m: {h: scores(W, h)[idx] for h in BUDGETS}
                     for idx, m in enumerate(("mean", "par2", "solved"))}
        row = {
            "pairs": n * (n - 1) // 2,
            "solvers": n,
            "reversals": {},
            "continuous": {},
            "continuous_budgets": 0,  # distinct endpoints, not counting limits
        }
        for m in by_metric:
            row['reversals'][m] = pair_reversals(by_metric[m], m=='solved')
        row['continuous'],row['continuous_budgets']=continuous_reversals(W, higher=True)
        out[str(y)] = row
        print(y,row)
    out['totals']={'pairs':sum(r['pairs'] for r in out.values()),
                   **{k:{m:sum(r[k][m] for r in out.values()) for m in by_metric}
                      for k in ('reversals','continuous')}}
    print('Totals',out['totals'])
    assert out==json.loads((ROOT/'results/metric_alignment.json').read_text())

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
