# -*- coding: utf-8 -*-
"""Second domain: 0-1 MIP (maximum independent set), two real HiGHS configurations.

Everything here is measured on this machine: the runtimes come from HiGHS, the
harness constant added to a re-verification comes from
experiments/wallclock_overhead.py (0.114 s, Appendix A.7).  The archive logic is
the paper's: heterogeneous caps, censored runs as one-sided intervals [c, H].

Outputs
    results/mip_times.csv   one row per (instance, solver)
    results/mip_board.csv   one row per (scenario, strategy)
"""

from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import csv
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
        "the MIP domain experiments need highspy: "
        "pip install -r requirements-extra.txt (" + str(exc) + ")"
    )

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from certrank import (  # noqa: E402
    REVERSAL, UNDECIDED, WIN_A, WIN_B, Archive, full_replay_cost,
    k_star_chain, k_star_reversal_lb, k_star_reversal_ub_union,
    policy_cheapest, policy_hardness, policy_random, policy_round_robin,
    run, truth_decision,
)
from certrank.cover import items_of  # noqa: E402

RES = os.path.join(HERE, "..", "results")
os.makedirs(RES, exist_ok=True)

H = 20.0
TIERS = np.array([0.5, 1.0, 2.0, 5.0, 10.0])
OVERHEAD = 0.114
N_INST = 40
SIZES = [70, 80, 90, 100, 110]
CONFIGS = {"default": {}, "noheur": {"mip_heuristic_effort": 0.0, "presolve": "off"}}


def graph(seed, n):
    rng = np.random.default_rng(1000 + seed)
    a = rng.random((n, n)) < 0.5
    return (np.triu(a, 1) | np.triu(a, 1).T).astype(float)


def solve_mis(a, config, time_limit):
    n = a.shape[0]
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("time_limit", float(time_limit))
    for k, v in config.items():
        h.setOptionValue(k, v)
    h.addVars(n, np.zeros(n), np.ones(n))
    h.changeColsCost(n, np.arange(n, dtype=np.int32), -np.ones(n))
    h.changeColsIntegrality(n, np.arange(n, dtype=np.int32),
                            np.array([highspy.HighsVarType.kInteger] * n))
    inf, idx = highspy.kHighsInf, np.arange(n, dtype=np.int32)
    for u in range(n):
        nbrs = np.nonzero(a[u, u + 1:])[0] + u + 1
        for v in nbrs:
            h.addRow(-inf, 1.0, 2, np.array([u, v], dtype=np.int32),
                     np.array([1.0, 1.0]))
    t0 = time.perf_counter()
    h.run()
    wall = time.perf_counter() - t0
    ok = h.getModelStatus() == highspy.HighsModelStatus.kOptimal
    return (wall if ok else None), wall


def measure():
    path = os.path.join(RES, "mip_times.csv")
    if os.path.exists(path):
        rows = []
        for r in csv.DictReader(open(path, encoding="utf-8")):
            rows.append({"inst": int(r["inst"]), "n": int(r["n"]), "solver": r["solver"],
                         "t": float(r["t"]) if r["t"] else None, "censored": int(r["censored"])})
        print("loaded cached", path)
        return rows
    rows = []
    t0 = time.time()
    for i in range(N_INST):
        n = SIZES[i % len(SIZES)]
        a = graph(i, n)
        for name, cfg in CONFIGS.items():
            t, wall = solve_mis(a, cfg, H)
            rows.append({"inst": i, "n": n, "solver": name,
                         "t": "" if t is None else round(t, 4),
                         "censored": int(t is None)})
        if i % 5 == 0:
            print(f"  {i}/{N_INST} elapsed {time.time() - t0:.0f}s", flush=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        r["t"] = float(r["t"]) if r["t"] != "" else None
    return rows


class MipDomain:
    def __init__(self, rows):
        insts = sorted({r["inst"] for r in rows})
        self.solvers = ["default", "noheur"]
        self.limit = H
        self.n_inst = len(insts)
        self.T = np.full((self.n_inst, 2), np.inf)
        self.size = np.zeros(self.n_inst)
        for r in rows:
            j = self.solvers.index(r["solver"])
            self.T[r["inst"], j] = np.inf if r["censored"] else r["t"]
            self.size[r["inst"]] = r["n"]

    def true_time(self, name):
        return self.T[:, self.solvers.index(name)]

    def hardness(self):
        return self.size.astype(float)

    def make_archive(self, A, B, capsA, capsB, a, idx=None):
        tA, tB = self.true_time(A), self.true_time(B)
        if idx is not None:
            tA, tB = tA[idx], tB[idx]
        capsA, capsB = np.asarray(capsA, float), np.asarray(capsB, float)
        cA, cB = tA > capsA, tB > capsB
        return (Archive(np.where(cA, capsA, tA), np.where(cA, self.limit, tA),
                        np.where(cB, capsB, tB), np.where(cB, self.limit, tB),
                        float(a), self.limit), tA, tB)


def reference(arc, tA, tB, kind):
    if kind == WIN_A:
        return k_star_chain(arc, tA, tB)
    if kind == REVERSAL:
        return k_star_reversal_ub_union(arc, tA, tB)
    return None


def board(rows, scenarios=20, n_sub=30, tiers=TIERS, seed0=0):
    d = MipDomain(rows)
    h = d.hardness()
    pol = {
        "cheapest": lambda: policy_cheapest,
        "round_robin": lambda: policy_round_robin(),
        "random": lambda: policy_random,
        "hard_easy": lambda: policy_hardness(h, "easy"),
        "hard_hard": lambda: policy_hardness(h, "hard"),
    }
    out = []
    for k in range(scenarios):
        seed = seed0 + k
        rng = np.random.default_rng(seed)
        idx = rng.choice(d.n_inst, size=n_sub, replace=False)
        capsA = rng.choice(tiers, size=n_sub)
        capsB = rng.choice(tiers, size=n_sub)
        arc, tA, tB = d.make_archive("default", "noheur", capsA, capsB, 0.01, idx=idx)
        truth = truth_decision(tA, tB, a=arc.a, H=arc.H)
        ref = reference(arc, tA, tB, truth.kind)
        ref_lb = k_star_reversal_lb(arc, tA, tB) if truth.kind == REVERSAL else None
        full = full_replay_cost(arc)
        for name, f in pol.items():
            res = run(f(), arc, tA, tB, seed=seed)
            rows_ = {"scenario": k, "kind": truth.kind, "ref": ref if ref else "",
                     "ref_lb": ref_lb if ref_lb else "", "full": full,
                     "strategy": name, "records": int(res.cost),
                     "billed": float(res.total_cost),
                     "realised": float(res.realised),
                     "measured": float(res.realised) + OVERHEAD * int(res.cost),
                     "err": int(res.decision.kind != UNDECIDED and truth.kind != UNDECIDED
                                and res.decision.kind != truth.kind),
                     "abstain": int(res.decision.kind == UNDECIDED)}
            out.append(rows_)
    path = os.path.join(RES, "mip_board.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    return out, path


def main():
    rows = measure()
    cens = sum(r["censored"] for r in rows)
    ts = [r["t"] for r in rows if not r["censored"]]
    print(f"{len(rows)} runs measured, {cens} censored at H={H}s; "
          f"runtimes min {min(ts):.2f}s median {np.median(ts):.2f}s max {max(ts):.2f}s")
    out, path = board(rows)
    print("board ->", path)
    import collections
    kinds = collections.Counter(r["kind"] for r in out if r["strategy"] == "cheapest")
    print("decisions:", dict(kinds))
    for name in ("cheapest", "round_robin", "random", "hard_easy", "hard_hard"):
        sub = [r for r in out if r["strategy"] == name]
        rec = np.mean([r["records"] for r in sub])
        sav = np.mean([1 - r["billed"] / r["full"] for r in sub if r["full"] > 0])
        savm = np.mean([1 - r["measured"] / (r["full"] + OVERHEAD * 0) for r in sub if r["full"] > 0])
        err = sum(r["err"] for r in sub)
        print(f"{name:12s} records {rec:6.2f}  billed-saving {100 * sav:5.1f}%  "
              f"measured-saving {100 * savm:5.1f}%  errors {err}")
    refs = [r["ref"] for r in out if r["strategy"] == "cheapest" and r["ref"] != ""]
    lbs = [r["ref_lb"] for r in out if r["strategy"] == "cheapest" and r["ref_lb"] not in ("", None)]
    if refs:
        print(f"k* reference mean {np.mean(refs):.2f}")
    if lbs:
        print(f"k* lower bound mean {np.mean(lbs):.2f}")


if __name__ == "__main__":
    main()
