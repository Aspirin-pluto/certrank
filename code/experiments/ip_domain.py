# -*- coding: utf-8 -*-
"""Second domain: 0-1 integer programming (maximum independent set), two engines.

Engine A is HiGHS 1.16.1 (via highspy), engine B is GLPK 5.0 (via swiglpk).  Both
solve the same ILP formulation, so the difference between them is solver
engineering, not modelling.  Runtimes are measured on this machine; the archive
is then built exactly as in the paper, with heterogeneous caps and censored runs
as one-sided intervals.

Outputs
    results/ip_times.csv   one row per (instance, engine)
    results/ip_board.csv   one row per (scenario, strategy)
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
    import swiglpk as glp
except ImportError as exc:              # pragma: no cover
    raise SystemExit(
        "the 0-1 programming domain needs highspy and swiglpk: "
        "pip install -r requirements-extra.txt (" + str(exc) + ")"
    )

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from certrank import (  # noqa: E402
    REVERSAL, UNDECIDED, WIN_A, Archive, full_replay_cost,
    k_star_chain, k_star_reversal_lb, k_star_reversal_ub_union,
    policy_cheapest, policy_hardness, policy_random, policy_round_robin,
    run, truth_decision,
)

RES = os.path.join(ROOT, "results")
os.makedirs(RES, exist_ok=True)

H = 4.0
TIERS = np.array([0.02, 0.05, 0.1, 0.2, 0.4])
SIZES = [50, 60, 70, 80, 90, 100]
PER_SIZE = 6
ENGINES = ["highs", "glpk"]


def graph(seed, n):
    rng = np.random.default_rng(seed)
    a = rng.random((n, n)) < 0.5
    return np.triu(a, 1) | np.triu(a, 1).T


def solve_highs(a, time_limit):
    n = a.shape[0]
    u, v = np.nonzero(np.triu(a, 1))
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("time_limit", float(time_limit))
    h.addVars(n, np.zeros(n), np.ones(n))
    h.changeColsCost(n, np.arange(n, dtype=np.int32), -np.ones(n))
    h.changeColsIntegrality(n, np.arange(n, dtype=np.int32),
                            np.array([highspy.HighsVarType.kInteger] * n))
    inf = highspy.kHighsInf
    for k in range(len(u)):
        h.addRow(-inf, 1.0, 2, np.array([u[k], v[k]], dtype=np.int32),
                 np.array([1.0, 1.0]))
    t0 = time.perf_counter()
    h.run()
    dt = time.perf_counter() - t0
    return (dt if h.getModelStatus() == highspy.HighsModelStatus.kOptimal else None)


def solve_glpk(a, time_limit):
    n = a.shape[0]
    u, v = np.nonzero(np.triu(a, 1))
    glp.glp_term_out(glp.GLP_OFF)
    lp = glp.glp_create_prob()
    glp.glp_set_obj_dir(lp, glp.GLP_MAX)
    glp.glp_add_cols(lp, n)
    for i in range(n):
        glp.glp_set_col_kind(lp, i + 1, glp.GLP_BV)
        glp.glp_set_obj_coef(lp, i + 1, 1.0)
    glp.glp_add_rows(lp, len(u))
    ind = glp.intArray(3)
    val = glp.doubleArray(3)
    for r in range(len(u)):
        glp.glp_set_row_bnds(lp, r + 1, glp.GLP_UP, 0.0, 1.0)
        ind[1], ind[2] = int(u[r]) + 1, int(v[r]) + 1
        val[1], val[2] = 1.0, 1.0
        glp.glp_set_mat_row(lp, r + 1, 2, ind, val)
    parm = glp.glp_iocp()
    glp.glp_init_iocp(parm)
    parm.presolve = glp.GLP_ON
    parm.tm_lim = int(time_limit * 1000)
    t0 = time.perf_counter()
    ret = glp.glp_intopt(lp, parm)
    dt = time.perf_counter() - t0
    glp.glp_delete_prob(lp)
    return (dt if ret == 0 else None)


SOLVERS = {"highs": solve_highs, "glpk": solve_glpk}


def measure():
    path = os.path.join(RES, "ip_times.csv")
    if os.path.exists(path):
        return list(csv.DictReader(open(path, encoding="utf-8")))
    rows = []
    t0 = time.time()
    for i in range(len(SIZES) * PER_SIZE):
        n = SIZES[i % len(SIZES)]
        a = graph(500 + i, n)
        for eng in ENGINES:
            t = SOLVERS[eng](a, 30.0)
            rows.append({"inst": i, "n": n, "engine": eng,
                         "t": "" if t is None else round(t, 4),
                         "failed": int(t is None)})
        if i % 3 == 0:
            print(f"  {i}/{len(SIZES) * PER_SIZE} elapsed {time.time() - t0:.0f}s", flush=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


class Ip:
    def __init__(self, rows):
        self.engines = ENGINES
        self.limit = H
        self.n_inst = len({r["inst"] for r in rows})
        self.T = np.full((self.n_inst, 2), np.inf)
        self.size = np.zeros(self.n_inst)
        for r in rows:
            j = self.engines.index(r["engine"])
            self.T[int(r["inst"]), j] = np.inf if int(r["failed"]) else float(r["t"])
            self.size[int(r["inst"])] = int(r["n"])

    def true_time(self, e):
        return self.T[:, self.engines.index(e)]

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


def main():
    rows = measure()
    ts = [float(r["t"]) for r in rows if not int(r["failed"])]
    bad = sum(int(r["failed"]) for r in rows)
    print(f"{len(rows)} runs, {bad} unfinished; t min {min(ts):.2f} "
          f"median {np.median(ts):.2f} max {max(ts):.2f}")
    d = Ip(rows)
    h = d.hardness()
    out = []
    for k in range(20):
        rng = np.random.default_rng(k)
        idx = np.arange(d.n_inst)
        capsA = rng.choice(TIERS, size=d.n_inst)
        capsB = rng.choice(TIERS, size=d.n_inst)
        arc, tA, tB = d.make_archive("highs", "glpk", capsA, capsB, 0.01, idx=idx)
        truth = truth_decision(tA, tB, a=arc.a, H=arc.H)
        if truth.kind == WIN_A:
            ref = k_star_chain(arc, tA, tB)
        elif truth.kind == REVERSAL:
            ref = k_star_reversal_ub_union(arc, tA, tB)
        else:
            ref = None
        full = full_replay_cost(arc)
        for name, pol in (("cheapest", policy_cheapest),
                          ("round_robin", policy_round_robin()),
                          ("random", policy_random),
                          ("hard_easy", policy_hardness(h, "easy")),
                          ("hard_hard", policy_hardness(h, "hard"))):
            r = run(pol, arc, tA, tB, seed=k)
            out.append({"scenario": k, "kind": truth.kind, "ref": ref or "",
                        "full": full, "strategy": name, "records": int(r.cost),
                        "bill": float(r.total_cost), "abstain": int(r.decision.kind == UNDECIDED),
                        "err": int(truth.kind != UNDECIDED and r.decision.kind != UNDECIDED
                                   and r.decision.kind != truth.kind)})
    path = os.path.join(RES, "ip_board.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    import collections
    print("decisions:", dict(collections.Counter(x["kind"] for x in out if x["strategy"] == "cheapest")))
    for name in ("cheapest", "round_robin", "random", "hard_easy", "hard_hard"):
        sub = [x for x in out if x["strategy"] == name]
        rec = np.mean([x["records"] for x in sub])
        sav = np.mean([1 - x["bill"] / x["full"] for x in sub if x["full"] > 0])
        print(f"{name:12s} records {rec:6.2f}  saving {100 * sav:5.1f}%  "
              f"errors {sum(x['err'] for x in sub)} abstain {sum(x['abstain'] for x in sub)}")
    refs = [x["ref"] for x in out if x["strategy"] == "cheapest" and x["ref"] not in ("", None)]
    if refs:
        print(f"k* mean {np.mean(refs):.2f}  -> cheapest ratio "
              f"{np.mean([x['records'] for x in out if x['strategy'] == 'cheapest']) / np.mean(refs):.2f}x")
    print("board ->", path)


if __name__ == "__main__":
    main()
