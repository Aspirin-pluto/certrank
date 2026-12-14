# -*- coding: utf-8 -*-
"""Real wall-clock price of a censored record (PicoSAT / pycosat 0.6.6, 40 random 3-SAT CNFs).

Design (one uncapped run per instance, then the caps are hypothetical):

  * run every instance once to completion, uncapped, and record its wall clock T_i;
  * the per-run process overhead o is measured as (wall clock) - (in-process solve time);
  * a record censored at budget c is, by definition, an instance with T_i > c; its
    billed price is c (the paper's convention) and the wall clock a buyer really pays
    when the run is redone is T_i + o.

Checked:
  * the realised/billed multiplier per budget tier and its spread across instances;
  * whether the multiplier is a per-tier constant (so a billed plan can be converted
    into a wall-clock plan by one number per tier);
  * the residual ordering question: does a cheaper record still cost less wall clock.

Writes code/results/real_price.csv and real_price_summary.json.
"""
from __future__ import annotations

import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time

CNF_DIR = _CR_ROOT + "/data/r3sat"
OUT = _CR_ROOT + "/code/results"
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_solve_worker.py")
CAPS = (0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 4.0)
HARD = 45.0


def solve_full(path):
    """Run the worker once, uncapped, and return (wall, in_process_dt, killed)."""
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
    files = sorted(os.listdir(CNF_DIR))
    runs = []
    t0 = time.time()
    for fi, name in enumerate(files):
        wall, dt, killed = solve_full(os.path.join(CNF_DIR, name))
        runs.append({"inst": name, "wall": wall, "dt": dt, "killed": int(killed)})
        print(f"[{fi + 1}/{len(files)}] {name} T={dt:.3f}s wall={wall:.3f}s "
              f"({time.time() - t0:.0f}s)", flush=True)
        part = os.path.join(OUT, "real_price_partial.csv")
        with open(part, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["inst", "wall", "dt", "killed"])
            w.writeheader()
            w.writerows(runs)

    overhead = [r["wall"] - r["dt"] for r in runs if not r["killed"]]
    o = statistics.median(overhead)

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

    with open(os.path.join(OUT, "real_price.csv"), "w", newline="", encoding="utf-8") as fh:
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
        "overhead_s": round(o, 4),
        "T_median": round(statistics.median([r["dt"] for r in runs]), 3),
        "T_p90": round(sorted(r["dt"] for r in runs)[int(0.9 * (len(runs) - 1))], 3),
        "T_max": round(max(r["dt"] for r in runs), 2),
        "tiers": tiers,
        "elapsed_s": round(time.time() - t0, 1),
    }
    with open(os.path.join(OUT, "real_price_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
