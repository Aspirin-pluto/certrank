"""Exact continuous-budget PAR-2 loss from the six-point champion shortlist.

Run python -B experiments/shortlist.py, then repeat with --check. Only the
result JSON is written. Runtime tables and existing leader-span results are read.
"""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

import numpy as np
import metric_alignment as m

OUT = Path(__file__).resolve().parents[1] / "results" / "shortlist.json"
THRESHOLDS = (0, 1, 5, 10)


def envelope(intercepts, slopes, indices, width):
    """Return (left, right, tied minimizers) on open cells, in runtime ticks."""
    groups = {}
    for i in indices:
        a, s = int(intercepts[i]), int(slopes[i])
        if s not in groups or a < groups[s][0]:
            groups[s] = (a, [i])
        elif a == groups[s][0]:
            groups[s][1].append(i)
    hull = []
    for s in sorted(groups, reverse=True):
        a, ids = groups[s]
        start = None
        while hull:
            old_a, old_s, _, old_start = hull[-1]
            start = F(a - old_a, old_s - s)
            if old_start is None or start > old_start:
                break
            hull.pop()
        if not hull:
            start = None
        hull.append((a, s, tuple(ids), start))
    cells = []
    for j, (_, _, ids, start) in enumerate(hull):
        left = max(F(0), start) if start is not None else F(0)
        end = hull[j + 1][3] if j + 1 < len(hull) else F(width)
        right = min(F(width), end)
        if left < right:
            cells.append((left, right, ids))
    return cells


def above_length(left, right, intercept, slope, threshold):
    """Exact measure where intercept + slope*t is strictly above threshold."""
    if slope == 0:
        return right - left if intercept > threshold else F(0)
    root = F(threshold - intercept, slope)
    if slope > 0:
        return max(F(0), right - max(left, root))
    return max(F(0), min(right, root) - left)


def quantity(value):
    return {"seconds": float(value), "exact_seconds": str(value)}


def self_check():
    assert envelope([0, 0, 10], [1, 1, -1], range(3), 10) == [
        (F(0), F(5), (0, 1)), (F(5), F(10), (2,))]
    assert above_length(F(0), F(10), 0, 1, 5) == 5
    assert above_length(F(0), F(10), 10, -1, 5) == 5
    assert above_length(F(0), F(10), 5, 0, 5) == 0
    assert above_length(F(0), F(10), 6, 0, 5) == 10
    assert above_length(F(0), F(10), -20, 1, 0) == 0


def measure(year, reference):
    _, names, w = m.load_year(year)
    n = len(w)
    grid = [m.scores(w, h)[1] for h in m.BUDGETS]
    grid_ids = [tuple(int(i) for i in np.flatnonzero(v == v.min())) for v in grid]
    shortlist = sorted(set().union(*map(set, grid_ids)))
    shortlist_set = set(shortlist)
    x = m.budget_points(w)
    a = m.score_curves(w, x, "par2")
    b = m.score_curves(w, x[1:], "par2", "left")
    widths = np.diff(x)
    slopes = (b - a[:, :-1]) // widths
    assert np.array_equal(a[:, :-1] + slopes * widths, b)
    lengths = {h: F(0) for h in THRESHOLDS}
    unique = {}
    tied = {}
    cells_count = 0
    for t, width in enumerate(widths):
        av, sv = a[:, t], slopes[:, t]
        full = envelope(av, sv, range(len(names)), int(width))
        kept = envelope(av, sv, shortlist, int(width))
        i = j = 0
        while i < len(full) and j < len(kept):
            fl, fr, leaders = full[i]
            kl, kr, retained = kept[j]
            left, right = max(fl, kl), min(fr, kr)
            if left < right:
                cells_count += 1
                f, k = leaders[0], retained[0]
                da, ds = int(av[k]) - int(av[f]), int(sv[k]) - int(sv[f])
                midpoint = (left + right) / 2
                assert da + ds * midpoint >= 0
                for h in THRESHOLDS:
                    lengths[h] += above_length(left, right, da, ds, h * n * m.S) / m.S
                if da + ds * midpoint > 0:
                    assert not shortlist_set.intersection(leaders)
                    duration = (right - left) / m.S
                    if len(leaders) == 1:
                        unique[names[f]] = unique.get(names[f], F(0)) + duration
                    else:
                        key = tuple(sorted(names[k] for k in leaders))
                        tied[key] = tied.get(key, F(0)) + duration
            if fr <= kr:
                i += 1
            if kr <= fr:
                j += 1
    unique_total, tied_total = sum(unique.values(), F(0)), sum(tied.values(), F(0))
    assert lengths[0] == unique_total + tied_total
    assert all(lengths[l] >= lengths[r] for l, r in zip(THRESHOLDS, THRESHOLDS[1:]))
    assert F(0) <= lengths[0] <= F(int(m.H - m.START), m.S)
    assert set(unique) <= set(reference)
    for name in set(unique) | set(reference):
        assert abs(float(unique.get(name, F(0))) - reference.get(name, 0)) < 1e-9, (year, name)
    return {
        "year": year, "instances": n, "published_columns": len(names),
        "shortlist": sorted(names[i] for i in shortlist),
        "shortlist_size": len(shortlist),
        "grid_champions": {str(h): sorted(names[i] for i in ids)
                           for h, ids in zip(m.BUDGETS, grid_ids)},
        "strict_loss_budget_length": {str(h): quantity(lengths[h]) for h in THRESHOLDS},
        "unique_missed_leader_length": quantity(unique_total),
        "unique_missed_leaders": {name: quantity(value) for name, value in sorted(unique.items())},
        "persistent_tied_missed_leader_length": quantity(tied_total),
        "persistent_tied_missed_leaders": [
            {"leaders": list(key), "length": quantity(value)} for key, value in sorted(tied.items())],
        "leader_span_verified": True,
        "runtime_intervals": len(widths), "envelope_cells": cells_count,
    }


def compute():
    self_check()
    reference = json.loads((m.ROOT / "results" / "leader_span.json").read_text(encoding="utf-8"))
    rows = [measure(year, reference[str(year)]) for year in m.YEARS]
    totals = {str(h): quantity(sum((F(row["strict_loss_budget_length"][str(h)]["exact_seconds"])
                                   for row in rows), F(0))) for h in THRESHOLDS}
    return {
        "window_seconds": [30, 5000], "grid_seconds": list(m.BUDGETS),
        "data_scope": "existing metric_alignment.load_year main-track columns (2021 ranked-only 45 columns, excluding the unranked stability entry; 2022/2023/2024 all 50/42/14 published solver columns), matching leader_span",
        "loss_definition": "min shortlisted mean PAR-2 minus min all published mean PAR-2, seconds",
        "shortlist_definition": "union of every champion at the six budgets, including all exact ties",
        "method": "integer-microsecond PAR-2 totals; right value at each runtime event and left limit at the next; exact rational lower-envelope crossings and strict threshold roots",
        "measure": "Lebesgue budget length in seconds; isolated ties and jump endpoints have zero length",
        "exact_seconds_format": "integer or numerator/denominator, reduced by fractions.Fraction",
        "years": rows, "totals_strict_loss_budget_length": totals,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="recompute and compare without writing")
    args = parser.parse_args()
    result = compute()
    if args.check:
        if not OUT.exists() or json.loads(OUT.read_text(encoding="utf-8")) != result:
            raise SystemExit("shortlist.json differs from recomputed results")
        print("shortlist checks passed (exact ties, strict thresholds, leader_span and saved output)")
    else:
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for row in result["years"]:
        print(row["year"], "shortlist", row["shortlist_size"],
              {h: v["seconds"] for h, v in row["strict_loss_budget_length"].items()},
              "unique", row["unique_missed_leader_length"]["seconds"],
              "tied", row["persistent_tied_missed_leader_length"]["seconds"])


if __name__ == "__main__":
    main()
