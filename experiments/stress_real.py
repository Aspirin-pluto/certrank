# -*- coding: utf-8 -*-
"""Generalisation stress test on the real SAT Competition 2023 archive.

(a) same-track: top-10 main solvers, 45 pairs, 4 cap-scenario seeds each. How often does
    the four-state rule decide, how often is the truth a reversal, how many records do
    cheapest-first / round-robin / random buy, and at what billed and realised cost?
(b) cross-track: cloud (cap 1000 s) vs main (cap 5000 s), 3 x 10 pairs with genuinely
    different caps. How many comparisons are decidable, and how often is the naive PAR-2
    conclusion contradicted by every consistent completion?

Writes code/results/stress_pairs.csv, stress_cross.csv, stress_summary.json.
"""
from __future__ import annotations

import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, _CR_ROOT + "/code")

from certrank.archive import Archive, complete_to_archive
from certrank.certify import certify, WIN_A, WIN_B, REVERSAL, UNDECIDED
from certrank.cover import full_replay_cost
from certrank.policies import policy_cheapest, policy_round_robin, policy_random, run
from certrank.sat2023 import Sat2023

RAW = _CR_ROOT + "/data/raw"
OUT = _CR_ROOT + "/code/results"
H = 5000.0
A = 30.0
EPS = 0.5
SEEDS = (0, 1, 2, 3)
TIERS = np.array([0.1, 0.25, 0.5, 0.8]) * H
STRATS = (("cheapest", policy_cheapest), ("round_robin", policy_round_robin()),
          ("random", policy_random))


def load_csv(rel):
    path = os.path.join(RAW, rel)
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = [r for r in csv.reader(fh) if r]
    head, body = rows[0], rows[1:]
    numeric = []
    for j in range(1, len(head)):
        ok = True
        for r in body:
            if j >= len(r) or r[j].strip() == "":
                ok = False
                break
            try:
                float(r[j])
            except ValueError:
                ok = False
                break
        if ok:
            numeric.append((j, head[j]))
    data = {r[0].strip(): {name: float(r[j]) for j, name in numeric} for r in body}
    return data, [name for _, name in numeric]


def rec(v, cap, sent):
    return (cap, H) if v >= sent - 1e-6 else (v, v)


def build_cross(cloud, cname, main, mname, hashes):
    n = len(hashes)
    A_lo = np.empty(n); A_hi = np.empty(n); B_lo = np.empty(n); B_hi = np.empty(n)
    for i, h in enumerate(hashes):
        A_lo[i], A_hi[i] = rec(cloud[h][cname], 1000.0, 2000.0)
        B_lo[i], B_hi[i] = rec(main[h][mname], 5000.0, 10000.0)
    return Archive(A_lo, A_hi, B_lo, B_hi, A, H)


def truth_of(tA, tB):
    return certify(complete_to_archive(tA, tB, A, H), eps=EPS)


def row_same(arc, tA, tB):
    d = certify(arc, eps=EPS)
    tr = truth_of(tA, tB)
    out = {"kind": d.kind, "truth": tr.kind}
    for name, fn in STRATS:
        r = run(fn, arc, tA, tB, eps=EPS, seed=0)
        out[name] = int(r.cost)
        out[name + "_billed"] = float(r.total_cost)
        out[name + "_real"] = float(r.realised)
        out[name + "_kind"] = r.decision.kind
        out[name + "_wrong"] = int(r.decision.kind not in (UNDECIDED,) and
                                   tr.kind not in (UNDECIDED,) and
                                   r.decision.kind != tr.kind)
    out["full_replay"] = float(full_replay_cost(arc))
    return out


def main() -> None:
    t0 = time.time()
    sat = Sat2023(limit=H)
    ranked = sat.rank_by_par2()
    top10 = [s for s, _ in ranked[:10]]
    print("top10:", top10, flush=True)

    rows = []
    for i in range(len(top10)):
        for j in range(i + 1, len(top10)):
            A_s, B_s = top10[i], top10[j]
            for seed in SEEDS:
                rng = np.random.default_rng(seed)
                capsA = rng.choice(TIERS, size=sat.n_inst)
                capsB = rng.choice(TIERS, size=sat.n_inst)
                arc, ta, tb = sat.make_archive(A_s, B_s, capsA, capsB, A)
                row = row_same(arc, ta, tb)
                row.update({"pair": f"{A_s} vs {B_s}", "seed": seed, "track": "main"})
                rows.append(row)
        print(f"[{time.time() - t0:6.1f}s] pair {i + 1}/9 done", flush=True)

    with open(os.path.join(OUT, "stress_pairs.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    kinds = {k: sum(1 for r in rows if r["kind"] == k) for k in (WIN_A, WIN_B, REVERSAL, UNDECIDED)}
    truths = {k: sum(1 for r in rows if r["truth"] == k) for k in (WIN_A, WIN_B, REVERSAL, UNDECIDED)}
    print("initial decision kinds:", kinds)
    print("truth kinds   :", truths)
    for s in ("cheapest", "round_robin", "random"):
        wrong = sum(int(r[s + "_wrong"]) for r in rows)
        dec = sum(1 for r in rows if r[s + "_kind"] != UNDECIDED)
        print(f"{s}: decided {dec}/{len(rows)}, wrong {wrong}")

    per_pair = {}
    for r in rows:
        per_pair.setdefault(r["pair"], []).append(r)
    worse = sum(1 for v in per_pair.values()
                if any(x["cheapest"] > x["round_robin"] for x in v))
    better = sum(1 for v in per_pair.values()
                 if all(x["cheapest"] <= x["round_robin"] for x in v))
    rel = [1.0 - float(r["cheapest"]) / float(r["round_robin"])
           for r in rows if float(r["round_robin"]) > 0]
    med = {s: float(np.median([r[s] for r in rows])) for s, _ in STRATS}
    print(f"pairs where cheapest ever buys more than round_robin: {worse}/{len(per_pair)}")
    print(f"pairs where cheapest never buys more than round_robin: {better}/{len(per_pair)}")
    print(f"median relative record saving vs round_robin: {np.median(rel):.3f}")
    print("median records bought:", med)

    cloud, cnames = load_csv(r"sc2023\results_cloud_detailed.csv")
    mdata, mnames = load_csv(r"sc2023\results_main_detailed.csv")
    hashes = [h for h in cloud if h in mdata]
    top_main = [s for s in top10 if s in mnames]
    cross = []
    for c in cnames:
        for m in top_main:
            arc = build_cross(cloud, c, mdata, m, hashes)
            d = certify(arc, eps=EPS)
            D = float(np.mean(np.minimum([mdata[h][m] for h in hashes], H)
                              - np.minimum([cloud[h][c] for h in hashes], H)))
            naive = "A" if D > 0 else "B" if D < 0 else "undecided"
            cross.append({"cloud": c, "main": m, "kind": d.kind, "naive": naive, "n": len(hashes)})
    with open(os.path.join(OUT, "stress_cross.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(cross[0].keys()))
        w.writeheader()
        w.writerows(cross)

    ck = {k: sum(1 for r in cross if r["kind"] == k) for k in (WIN_A, WIN_B, REVERSAL, UNDECIDED)}
    unsound = sum(1 for r in cross if (r["naive"] == "A" and r["kind"] == WIN_B)
                  or (r["naive"] == "B" and r["kind"] == WIN_A))
    print("cross kinds:", ck, "of", len(cross))
    print("naive sign contradicted by every consistent completion:", unsound)

    with open(os.path.join(OUT, "stress_summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"n_pairs": len(per_pair), "kinds": kinds, "truth": truths,
                   "cross_kinds": ck, "cross_unsound": unsound, "worse_pairs": worse,
                   "better_pairs": better, "median_rel_saving": float(np.median(rel)),
                   "median_records": med, "elapsed_s": round(time.time() - t0, 1)}, fh, indent=2)


if __name__ == "__main__":
    main()
