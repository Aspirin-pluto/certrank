"""Compare budget dependence of capped mean, PAR-2 and solved-count orders.

Uses the public main-track tables of 2021--2024.  The six-budget grid is
30, 60, 100, 300, 1,000 and 5,000 seconds.  The continuous-window count scans
every distinct record endpoint in [30, 5000] seconds and every midpoint, so
the sign is piecewise constant on all intervals between endpoints.  The
output supports the metric-alignment paragraph and Table 'tab:metrics' in
Section 6.1 and the supporting report.  Run from the repository root:

    python experiments/metric_alignment.py
"""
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
    mean = np.minimum(W, cap).mean(axis=0) / S
    par2 = np.where(W <= cap, W, 2 * cap).mean(axis=0) / S
    solved = (W <= cap).sum(axis=0)
    return mean, par2, solved


def strict_sign(a, b, higher_better=False):
    d = a - b
    if higher_better:
        d = -d
    return int(np.sign(np.where(np.abs(d) < 1e-9, 0.0, d)))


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
    """All record endpoints in the window plus every interval midpoint."""
    x = np.unique(W[(W >= START) & (W <= H)])
    mid = (x[:-1] + x[1:]) // 2
    return np.unique(np.concatenate(([START, H], x, mid))).astype(np.int64)


def score_curves(W, pts, metric):
    """Scores for every solver (columns) at every budget in pts (ticks)."""
    A = np.sort(W, axis=0)
    nrow, ncol = W.shape
    P = np.concatenate(
        [np.zeros((1, ncol), dtype=np.int64), np.cumsum(A, axis=0)], axis=0)
    out = np.empty((ncol, len(pts)), dtype=np.float64)
    for col in range(ncol):
        idx = np.searchsorted(A[:, col], pts, side="right")
        pref = P[idx, col].astype(np.float64)
        if metric == "mean":
            out[col] = (pref + (nrow - idx) * pts) / (nrow * S)
        elif metric == "par2":
            out[col] = (pref + 2.0 * (nrow - idx) * pts) / (nrow * S)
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
        if higher and metric == "solved":
            sc = -sc
        count = 0
        tol = 1e-9
        for i, j in combinations(range(n), 2):
            d = sc[i] - sc[j]
            if (d > tol).any() and (d < -tol).any():
                count += 1
        counts[metric] = count
    return counts, len(pts)


def top_k_overlap(sc, k):
    a = set(np.argsort(sc[BUDGETS[0]], kind="stable")[:k])
    b = set(np.argsort(sc[BUDGETS[-1]], kind="stable")[:k])
    return len(a & b)


def kendall_tau_b(a, b):
    """Kendall tau-b between two score vectors (lower scores first)."""
    n = len(a)
    concordant = discordant = ties_a = ties_b = 0
    for i, j in combinations(range(n), 2):
        da = a[i] - a[j]
        db = b[i] - b[j]
        sa = 0 if abs(da) < 1e-9 else int(np.sign(da))
        sb = 0 if abs(db) < 1e-9 else int(np.sign(db))
        if sa == 0 and sb == 0:
            continue
        if sa == 0:
            ties_a += 1
        elif sb == 0:
            ties_b += 1
        elif sa == sb:
            concordant += 1
        else:
            discordant += 1
    total = concordant + discordant + ties_a + ties_b
    denom = np.sqrt((total - ties_a) * (total - ties_b))
    return float((concordant - discordant) / denom) if denom else 0.0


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
            "continuous_budgets": 0,
            "tau_30_5000": {},
            "top1_changes": {},
            "top3_overlap": {},
            "top5_overlap": {},
            "top10_overlap": {},
            "disagreements_5000": {},
            "top1_30": {},
            "top1_5000": {},
        }
        for m, higher in (("mean", False), ("par2", False), ("solved", True)):
            sc = by_metric[m]
            row["reversals"][m] = pair_reversals(sc, higher)
            ranked = {h: (-sc[h] if higher else sc[h]) for h in BUDGETS}
            for k in (3, 5, 10):
                row[f"top{k}_overlap"][m] = top_k_overlap(ranked, k)
            row["top1_changes"][m] = bool(
                set(np.argsort(ranked[BUDGETS[0]], kind="stable")[:1]) !=
                set(np.argsort(ranked[BUDGETS[-1]], kind="stable")[:1]))
            row["top1_30"][m] = names[int(np.argmin(ranked[BUDGETS[0]]))]
            row["top1_5000"][m] = names[int(np.argmin(ranked[BUDGETS[-1]]))]
            row["tau_30_5000"][m] = kendall_tau_b(
                ranked[BUDGETS[0]], ranked[BUDGETS[-1]])
        cont, npts = continuous_reversals(W, higher=True)
        row["continuous"] = cont
        row["continuous_budgets"] = npts
        # cross-metric strict disagreement at 5,000 s
        for a, b in (("mean", "par2"), ("mean", "solved"), ("par2", "solved")):
            count = 0
            sa = by_metric[a][5000]
            sb = by_metric[b][5000]
            for i, j in combinations(range(n), 2):
                da = sa[i] - sa[j]
                db = sb[i] - sb[j]
                if a == "solved":
                    da = -da
                if b == "solved":
                    db = -db
                if abs(da) < 1e-9 or abs(db) < 1e-9:
                    continue
                if np.sign(da) != np.sign(db):
                    count += 1
            row["disagreements_5000"][f"{a}-{b}"] = count
        out[y] = row
        print(f"== {y}: {n} solvers, {row['pairs']} pairs ==")
        print("  reversals:", row["reversals"],
              "continuous:", row["continuous"],
              f"({row['continuous_budgets']} budgets)")
        print("  tau(30,5000):", {k: round(v, 3)
                                 for k, v in row["tau_30_5000"].items()})
        print("  top1 changes:", row["top1_changes"])
        print("  top3/5/10 overlap:", {m: [row[f"top{k}_overlap"][m]
                                          for k in (3, 5, 10)]
                                       for m in ("mean", "par2", "solved")})
        print("  disagreements 5000:", row["disagreements_5000"])
        print("  top1 30/5000:", row["top1_30"], row["top1_5000"])

    totals = {
        "pairs": sum(out[y]["pairs"] for y in YEARS),
        "reversals": {m: sum(out[y]["reversals"][m] for y in YEARS)
                      for m in ("mean", "par2", "solved")},
        "continuous": {m: sum(out[y]["continuous"][m] for y in YEARS)
                       for m in ("mean", "par2", "solved")},
        "disagreements_5000": {
            k: sum(out[y]["disagreements_5000"][k] for y in YEARS)
            for k in ("mean-par2", "mean-solved", "par2-solved")},
        "top3_overlap": {m: sum(out[y]["top3_overlap"][m] for y in YEARS)
                         for m in ("mean", "par2", "solved")},
    }
    out["totals"] = totals
    print("== totals ==", totals)

    result_dir = ROOT / "results"
    result_dir.mkdir(exist_ok=True)
    (result_dir / "metric_alignment.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")

    def tex_int(value):
        return f"{value:,}".replace(",", "\\,")

    lines = []
    for y in YEARS:
        row = out[y]
        r = row["reversals"]
        t = row["tau_30_5000"]
        d = row["disagreements_5000"]
        lines.append(
            f"{y} & {tex_int(row['pairs'])} & {r['mean']} & {r['par2']} & "
            f"{r['solved']} & {t['mean']:.3f} & {t['par2']:.3f} & "
            f"{t['solved']:.3f} & {d['mean-par2']} & {d['mean-solved']} & "
            f"{d['par2-solved']} \\\\")
    lines.append(
        f"All & {tex_int(totals['pairs'])} & {tex_int(totals['reversals']['mean'])} & "
        f"{tex_int(totals['reversals']['par2'])} & {tex_int(totals['reversals']['solved'])} & "
        f"-- & -- & -- & {totals['disagreements_5000']['mean-par2']} & "
        f"{totals['disagreements_5000']['mean-solved']} & "
        f"{totals['disagreements_5000']['par2-solved']} \\\\")
    (result_dir / "metric_alignment_rows.tex").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    print("wrote results/metric_alignment.json and results/metric_alignment_rows.tex")


if __name__ == "__main__":
    main()
