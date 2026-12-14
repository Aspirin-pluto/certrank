# -*- coding: utf-8 -*-
"""Larger wall-clock study: 120 random 3-SAT instances, one uncapped run each.

Same protocol as real_price.py (generate CNFs, run once to completion with a 45 s
hard kill, price the caps arithmetically). Writes real_price_big.csv and
real_price_big_summary.json; the 40-instance run stays as the pilot.
"""
from __future__ import annotations

import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import json
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = _CR_ROOT
CNF_DIR = os.path.join(ROOT, "data", "r3sat120")
OUT = os.path.join(ROOT, "code", "results")
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_solve_worker.py")
CAPS = (0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 4.0)
HARD = 45.0
N_INST = 120


def gen_cnf(path, n, seed):
    rng = random.Random(seed)
    m = int(round(4.267 * n))
    cls = []
    for _ in range(m):
        vs = rng.sample(range(1, n + 1), 3)
        cls.append(" ".join(str(v if rng.random() < 0.5 else -v) for v in vs) + " 0")
    with open(path, "w", encoding="ascii") as fh:
        fh.write(f"c random 3-SAT n={n} m={m} seed={seed}\n")
        fh.write(f"p cnf {n} {m}\n")
        fh.write("\n".join(cls) + "\n")


def make_instances():
    os.makedirs(CNF_DIR, exist_ok=True)
    sizes = [180, 190, 200, 210, 220, 230, 240, 250, 260, 270, 280, 300]
    for i in range(N_INST):
        path = os.path.join(CNF_DIR, f"b{i:03d}.cnf")
        if not os.path.exists(path):
            gen_cnf(path, sizes[i % len(sizes)], seed=10000 + i)


def solve_full(path):
    fd, out = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    os.remove(out)
    t0 = time.perf_counter()
    p = subprocess.Popen([sys.executable, WORKER, path, out],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    killed = False
    try:
        p.wait(timeout=HARD)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
        killed = True
    wall = time.perf_counter() - t0
    dt = wall
    if os.path.exists(out):
        try:
            with open(out, encoding="utf-8") as fh:
                dt = float(json.load(fh)["dt"])
        except Exception:  # noqa: BLE001
            pass
        os.remove(out)
    return wall, dt, killed


def main() -> None:
    make_instances()
    files = sorted(f for f in os.listdir(CNF_DIR) if f.endswith(".cnf"))
    runs = []
    t0 = time.time()
    for fi, name in enumerate(files):
        wall, dt, killed = solve_full(os.path.join(CNF_DIR, name))
        runs.append({"inst": name, "wall": wall, "dt": dt, "killed": int(killed)})
        print(f"[{fi + 1}/{len(files)}] {name} T={dt:.3f} killed={int(killed)} "
              f"({time.time() - t0:.0f}s)", flush=True)
        part = os.path.join(OUT, "real_price_big_partial.csv")
        with open(part, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["inst", "wall", "dt", "killed"])
            w.writeheader()
            w.writerows(runs)

    ok_runs = [r for r in runs if not r["killed"]]
    overhead = [r["wall"] - r["dt"] for r in ok_runs]
    o = statistics.median(overhead) if overhead else 0.0
    rows = []
    for r in runs:
        ok = not r["killed"]
        T = r["dt"] + (o if ok else 0.0)
        for c in CAPS:
            cens = T > c or not ok
            rows.append({"inst": r["inst"], "T": round(T, 4), "cap": c,
                         "censored": int(cens), "resolved": int(ok),
                         "billed": round(c if cens else T, 4),
                         "realised": round(T, 4) if ok else "",
                         "ratio": round(T / c, 4) if (cens and ok) else 1.0})
    with open(os.path.join(OUT, "real_price_big.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    tiers = {}
    for c in CAPS:
        rr = [x for x in rows if x["cap"] == c and x["censored"] and x["resolved"]]
        if not rr:
            tiers[str(c)] = {"censored": 0}
            continue
        ratios = sorted(x["ratio"] for x in rr)
        tiers[str(c)] = {
            "censored": len(rr),
            "unresolved": sum(1 for x in rows if x["cap"] == c and not x["resolved"]),
            "median": round(statistics.median(ratios), 2),
            "p25": round(ratios[len(ratios) // 4], 2),
            "p75": round(ratios[(3 * len(ratios)) // 4], 2),
            "max": round(ratios[-1], 1),
        }
    summary = {
        "instances": len(runs),
        "resolved": len(ok_runs),
        "unresolved": len(runs) - len(ok_runs),
        "overhead_s": round(o, 4),
        "T_median": round(statistics.median([r["dt"] for r in runs]), 3),
        "T_p90": round(sorted(r["dt"] for r in runs)[int(0.9 * (len(runs) - 1))], 3),
        "tiers": tiers,
        "elapsed_s": round(time.time() - t0, 1),
    }
    with open(os.path.join(OUT, "real_price_big_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
