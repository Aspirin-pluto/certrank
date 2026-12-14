# -*- coding: utf-8 -*-
"""Second instance family and second solver pair, measured on this machine.

Random 3-SAT at the satisfiability threshold (m/n = 4.267), two engines from
different families (Cadical 1.5.3 "cadical153" and Glucose 3 "glucose3"), a hard
cap of H seconds enforced by a child process.  A run that exceeds H is censored,
exactly as a competition log would record it.

Usage
    python experiments/r3sat_domain.py            # measure + board
    python experiments/r3sat_domain.py --child I S  # internal: one run
"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import argparse
import csv
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = _CR_ROOT + "/_site"
sys.path.insert(0, SITE)
os.environ["PATH"] = SITE + os.pathsep + os.environ.get("PATH", "")
sys.path.insert(0, ROOT)

import numpy as np                      # noqa: E402

from certrank import (  # noqa: E402
    REVERSAL, UNDECIDED, WIN_A, Archive, full_replay_cost,
    k_star_chain, k_star_reversal_lb, k_star_reversal_ub_union,
    policy_cheapest, policy_hardness, policy_random, policy_round_robin,
    run, truth_decision,
)

RES = os.path.join(ROOT, "results")
DATA = os.path.join(ROOT, "..", "data", "r3sat")
os.makedirs(RES, exist_ok=True)
os.makedirs(DATA, exist_ok=True)

H = 15.0
TIERS = np.array([0.1, 0.25, 0.5, 1.0, 2.0])
SIZES = [250, 300, 350, 400]
PER_SIZE = 10
SOLVERS = ["cadical153", "glucose3"]
RATIO = 4.267


def child(inst, solver):
    from pysat.solvers import Cadical153, Glucose3
    path = os.path.join(DATA, f"i{inst}.cnf")
    cls = {"cadical153": Cadical153, "glucose3": Glucose3}[solver]
    t0 = time.perf_counter()
    with cls(bootstrap_with=_clauses(path)) as s:
        sat = s.solve()
    print(json.dumps({"sat": bool(sat), "t": time.perf_counter() - t0}))


def _clauses(path):
    with open(path) as fh:
        head = fh.readline()
        while head.startswith("c"):
            head = fh.readline()
        for line in fh:
            yield [int(x) for x in line.split()[:-1]]


def make_instances():
    rng = np.random.default_rng(2024)
    for i, n in enumerate(SIZES):
        for k in range(PER_SIZE):
            idx = i * PER_SIZE + k
            path = os.path.join(DATA, f"i{idx}.cnf")
            if os.path.exists(path):
                continue
            m = int(round(n * RATIO))
            cls = []
            for _ in range(m):
                vs = rng.choice(np.arange(1, n + 1), size=3, replace=False)
                signs = rng.choice([1, -1], size=3)
                cls.append(list(vs * signs))
            with open(path, "w") as fh:
                fh.write(f"p cnf {n} {m}\n")
                for c in cls:
                    fh.write(" ".join(map(str, c)) + " 0\n")


def measure():
    out = os.path.join(RES, "r3sat_times.csv")
    if os.path.exists(out):
        return list(csv.DictReader(open(out, encoding="utf-8")))
    make_instances()
    rows = []
    t0 = time.time()
    for inst in range(len(SIZES) * PER_SIZE):
        for solver in SOLVERS:
            try:
                p = subprocess.run([sys.executable, os.path.abspath(__file__), "--child",
                                    str(inst), solver],
                                   capture_output=True, text=True, timeout=H)
                info = json.loads(p.stdout.strip().splitlines()[-1])
                t, cens = info["t"], 0
            except subprocess.TimeoutExpired:
                t, cens = None, 1
            rows.append({"inst": inst, "solver": solver,
                         "t": "" if t is None else round(t, 4), "censored": cens})
        if inst % 5 == 0:
            print(f"  {inst}/{len(SIZES) * PER_SIZE} elapsed {time.time() - t0:.0f}s", flush=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


class R3sat:
    def __init__(self, rows):
        self.solvers = SOLVERS
        self.limit = H
        self.n_inst = len({r["inst"] for r in rows})
        self.T = np.full((self.n_inst, 2), np.inf)
        for r in rows:
            j = self.solvers.index(r["solver"])
            self.T[int(r["inst"]), j] = np.inf if int(r["censored"]) else float(r["t"])

    def true_time(self, s):
        return self.T[:, self.solvers.index(s)]

    def hardness(self):
        return (self.T == np.inf).sum(axis=1).astype(float)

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
    cens = sum(int(r["censored"]) for r in rows)
    ts = [float(r["t"]) for r in rows if not int(r["censored"])]
    print(f"{len(rows)} runs, {cens} censored at H={H}s; "
          f"t min {min(ts):.2f} median {np.median(ts):.2f} max {max(ts):.2f}")
    d = R3sat(rows)
    h = d.hardness()
    out = []
    for k in range(20):
        seed = k
        rng = np.random.default_rng(seed)
        idx = np.arange(d.n_inst)
        capsA = rng.choice(TIERS, size=d.n_inst)
        capsB = rng.choice(TIERS, size=d.n_inst)
        arc, tA, tB = d.make_archive("cadical153", "glucose3", capsA, capsB, 0.01, idx=idx)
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
            r = run(pol, arc, tA, tB, seed=seed)
            out.append({"scenario": k, "kind": truth.kind, "ref": ref or "",
                        "full": full, "strategy": name, "records": int(r.cost),
                        "bill": float(r.total_cost),
                        "err": int(truth.kind != UNDECIDED and r.decision.kind != UNDECIDED
                                   and r.decision.kind != truth.kind),
                        "abstain": int(r.decision.kind == UNDECIDED)})
    path = os.path.join(RES, "r3sat_board.csv")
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
        print(f"k* mean {np.mean(refs):.2f}")
    print("board ->", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--child", nargs=2, metavar=("INST", "SOLVER"))
    a = ap.parse_args()
    if a.child:
        child(int(a.child[0]), a.child[1])
    else:
        main()
