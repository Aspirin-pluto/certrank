"""Retrospective coarsening of the 5,000-second sweep.

Reads the per-run records and treats the 99 common formulas as if every
record had been cut at c in {30, 60, 100, 300, 600, 1000} seconds while
keeping the 5,000-second horizon.  For all six solver pairs it measures the
initial state and the cheapest-first / round-robin reveal cost on [30, 5000].
Writes results/coarsening.json and results/coarsening_rows.tex.
"""
from itertools import combinations
from pathlib import Path
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from audit import S, H, certify_ticks, run  # noqa: E402

HERE = Path(__file__).resolve().parent
SOLVERS = ("cadical195", "mergesat3", "glucose4", "maplesat")
CAPS = (30, 60, 100, 300, 600, 1000)


def load_times():
    rows = [json.loads(line) for line in
            (HERE / "run/runs.jsonl").read_text(encoding="utf-8").splitlines()]
    bad = {r["instance_id"] for r in rows if r["status"] == "error"}
    by = {(r["instance_id"], r["solver"]):
          max(0, min(float(r["solve_s"]), 5000.0))
          for r in rows if r["instance_id"] not in bad}
    ids = sorted({k[0] for k in by})
    out = {}
    for solver in SOLVERS:
        out[solver] = np.rint(
            np.array([by[(i, solver)] for i in ids]) * S).astype(np.int64)
    return ids, out


def main():
    ids, times = load_times()
    out = {"n": len(ids), "window_s": [30, 5000], "caps_s": list(CAPS),
           "pairs": {}, "records": [], "summary": []}
    for a, b in combinations(SOLVERS, 2):
        t = np.column_stack((times[a], times[b]))
        truth = certify_ticks(t, t, 30 * S, H)
        pair = f"{a}-{b}"
        rows = []
        for c in CAPS:
            caps = np.full_like(t, c * S)
            r = run(t, caps, 30 * S, 0, 1, ["cheap", "rr"])
            row = dict(
                pair=pair, cap_s=c, censored_records=int(r["m"]),
                initial=r["initial"], truth=r["truth"],
                cheap_queries=int(r["cheap"]),
                cheap_bill_s=float(r["cheap_bill"]),
                rr_queries=int(r["rr"]), rr_bill_s=float(r["rr_bill"]))
            rows.append(row)
            out["records"].append(row)
        out["pairs"][pair] = {"truth": truth, "records": rows}
        print(pair, truth)
    for c in CAPS:
        rows = [r for r in out["records"] if r["cap_s"] == c]
        out["summary"].append(dict(
            cap_s=c,
            open_archives=sum(r["initial"] == "?" for r in rows),
            certified_initially=sum(r["initial"] != "?" for r in rows),
            total_cheap_queries=sum(r["cheap_queries"] for r in rows),
            total_rr_queries=sum(r["rr_queries"] for r in rows),
            censored_min=min(r["censored_records"] for r in rows),
            censored_max=max(r["censored_records"] for r in rows),
            total_censored=sum(r["censored_records"] for r in rows)))
        print("cap", c, out["summary"][-1])
    gm = out["pairs"]["glucose4-maplesat"]
    assert gm["truth"] == "R"
    assert [r["initial"] for r in gm["records"]] == ["?", "?", "R", "R", "R", "R"]
    print("glucose4-maplesat:",
          [(r["cap_s"], r["initial"], r["censored_records"],
            r["cheap_queries"], r["rr_queries"], r["cheap_bill_s"])
           for r in gm["records"]])
    assert all(out["pairs"][p]["truth"] in ("A", "B", "R")
               for p in out["pairs"])
    assert sum(r["initial"] != "?" for r in out["records"]) == 4

    lines = []
    for s in out["summary"]:
        lines.append(
            f"{s['cap_s']} & {s['censored_min']}--{s['censored_max']} & "
            f"{s['open_archives']} & {s['total_cheap_queries']} & "
            f"{s['total_rr_queries']} & {s['certified_initially']} \\\\")
    outdir = HERE / "results"
    outdir.mkdir(exist_ok=True)
    (outdir / "coarsening.json").write_text(
        json.dumps(out, indent=2) + "\n", encoding="utf-8")
    (outdir / "coarsening_rows.tex").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    print("wrote results/coarsening.json and results/coarsening_rows.tex")


if __name__ == "__main__":
    main()
