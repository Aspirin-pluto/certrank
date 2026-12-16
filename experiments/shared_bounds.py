"""Checks the shared-query bounds of Proposition 7.

The first part reads the 38 open 2022 comparisons and verifies the separated
frontier (Corollary 3) used in Section 6.2.  The second part enumerates small
two-cap panels with shared missing records and checks the lower and upper
bounds against the exact maximum over all query subsets and integer answer
values.  It also checks that the mixed answer construction attains the lower
bound.
"""
import argparse
import csv
import itertools
import json
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from certrank.ticks import certify_ticks  # noqa: E402


def read_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def check_real():
    cross = read_rows(ROOT / "results/cross_pairs.csv")
    rows = [r for r in cross if r["year"] == "2022" and r["state"] == "?"]
    b_a = sorted(int(r["best_A"]) for r in rows)
    b_r = sorted(int(r["best_R"]) for r in rows)
    assert len(rows) == 38 and len(b_a) == len(b_r)
    separated = max(b_a) < min(b_r)
    assert separated and max(b_a) == 41 and min(b_r) == 139
    frontier = read_rows(ROOT / "results/long/frontier.csv")
    by_k = {int(r["k"]): (int(r["all_fast"]), int(r["all_slow"]),
                          int(r["max_settled"])) for r in frontier}
    checked = 0
    for k in range(180):
        wins = sum(1 for x in b_a if x <= k)
        slow = sum(1 for x in b_r if x <= k)
        assert by_k[k][0] == wins and by_k[k][1] == slow
        assert by_k[k][2] == wins
        checked += 1
    return dict(real_pairs=len(rows), win_thresholds=[min(b_a), max(b_a)],
                reversal_thresholds=[min(b_r), max(b_r)],
                separated=separated, frontier_rows=checked)


def make_panel(rng, m, p, c, H, a, J, tries=20000):
    for _ in range(tries):
        bvecs = [tuple(rng.randint(0, H) for _ in range(p + m)) for _ in range(J)]
        ok = True
        for bvec in bvecs:
            sb = sum(bvec)
            if not (m * c < sb < m * H):
                ok = False
                break
            for h in range(a, c + 1):
                if sum(min(x, h) for x in bvec) <= m * h:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return dict(m=m, p=p, c=c, H=H, a=a, Bs=bvecs)
    return None


def states_for(panel, pair, answers):
    m, p, c, H = panel["m"], panel["p"], panel["c"], panel["H"]
    n = p + m
    lo = np.zeros((n, 2), dtype=np.int64)
    hi = np.zeros((n, 2), dtype=np.int64)
    lo[:, 0] = c
    hi[:, 0] = H
    lo[:p, 0] = hi[:p, 0] = 0
    for i, v in answers.items():
        lo[p + i, 0] = hi[p + i, 0] = v
    lo[:, 1] = hi[:, 1] = np.array(panel["Bs"][pair], dtype=np.int64)
    return certify_ticks(lo, hi, panel["a"], panel["H"], 0)


def thresholds(panel):
    m, c, H = panel["m"], panel["c"], panel["H"]
    out = []
    for bvec in panel["Bs"]:
        sb = sum(bvec)
        out.append(((m * H - sb) // (H - c) + 1,
                    (sb - m * c) // (H - c) + 1))
    return out


def brute_opt(panel):
    m, c, H = panel["m"], panel["c"], panel["H"]
    J = len(panel["Bs"])
    values = range(c, H + 1)
    out = []
    for k in range(m + 1):
        best = 0
        for subset in itertools.combinations(range(m), k):
            for answers in itertools.product(values, repeat=k):
                st = [states_for(panel, j, dict(zip(subset, answers)))
                      for j in range(J)]
                best = max(best, sum(s != "?" for s in st))
        out.append(best)
    return out


def check_synthetic(seed, wanted):
    rng = random.Random(seed)
    tested = separated = bound_checks = lower_checks = 0
    for trial in range(400):
        if tested >= wanted:
            break
        panel = make_panel(rng, m=rng.choice([2, 3]), p=1, c=3,
                           H=rng.choice([8, 10]), a=1, J=2)
        if panel is None:
            continue
        tested += 1
        th = thresholds(panel)
        opt = brute_opt(panel)
        for k in range(panel["m"] + 1):
            na = lambda v: sum(1 for a, r in th if a <= v)
            nr = lambda v: sum(1 for a, r in th if r <= v)
            low = max(na(v) + nr(k - v) for v in range(k + 1))
            high = sum(1 for a, r in th if a <= k or r <= k)
            assert low <= opt[k] <= high, (trial, k, low, opt[k], high, th)
            best_v = max(range(k + 1), key=lambda v: na(v) + nr(k - v))
            answers = {i: panel["c"] for i in range(best_v)}
            answers.update({i: panel["H"] for i in range(best_v, k)})
            decided = sum(states_for(panel, j, answers) != "?"
                          for j in range(len(panel["Bs"])))
            assert decided >= low, (trial, k, best_v, decided, low)
            lower_checks += 1
            bound_checks += 1
            if max(a for a, r in th) < min(r for a, r in th):
                separated += 1
                expect = sum(1 for a, r in th if a <= k)
                assert opt[k] == expect, (trial, k, expect, opt[k])
    return dict(panels=tested, bound_checks=bound_checks,
                lower_checks=lower_checks, separated_checks=separated)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="scratch/shared_bounds")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = dict(real=check_real(),
                   synthetic=check_synthetic(20261215, 60))
    with open(out / "summary.json", "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
