"""Cross-track audit of the 2021 main and cloud tracks.

The official 2021 results rank 45 main-track solvers and six cloud-track
entries.  The released files additionally contain the unranked stability
column ``CaDiCaL_Stability_HC`` and the hors-concours entry ``mallobhc``;
the default analysis excludes both and reports the full-table version as a
sensitivity check.  For every cloud--main pair we build the interval archive
from the released tables and run the exact window test on [30, 5000] seconds.
Cloud timeout rows are [1000, 5000].  A ``memout`` row has no recorded time;
the primary convention treats it as unknown [0, 5000], and the sensitivity
convention treats it as [1000, 5000].  Results are written to
results/cross2021.json and results/cross2021.csv.

    python experiments/audit2021.py
"""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "experiments"))
from certrank.ticks import certify_ticks  # noqa: E402
import sc2021  # noqa: E402

START = 30 * sc2021.S
H = sc2021.H


def tally(states):
    c = Counter(states)
    return [c.get(s, 0) for s in "ABR?"]


def analyse(ranked_only, write_rows=None):
    keys, main_names, W = sc2021.load_main(ranked_only=ranked_only)
    cloud_keys, cloud_names, raw = sc2021.load_cloud(ranked_only=ranked_only)
    assert keys == cloud_keys
    T = np.minimum(W, H)                      # main-track point intervals
    out = {}
    for mem_at_cap in (False, True):
        lc, uc = sc2021.cloud_intervals(raw, memout_at_cap=mem_at_cap)
        tag = "at_cap" if mem_at_cap else "unknown"
        states = []
        by = defaultdict(list)
        for j, cname in enumerate(cloud_names):
            for k, mname in enumerate(main_names):
                lo = np.column_stack((lc[:, j], T[:, k]))
                hi = np.column_stack((uc[:, j], T[:, k]))
                st = certify_ticks(lo, hi, START, H)
                states.append(st)
                by[cname].append(st)
                if write_rows is not None:
                    write_rows.append({
                        "convention": tag, "cloud": cname, "main": mname,
                        "state": st, "cloud_wins": int(st == "A"),
                        "main_wins": int(st == "B"), "reversal": int(st == "R"),
                        "open": int(st == "?"),
                        "cloud_timeouts": int(sum(
                            isinstance(row[j], str) and row[j] == "timeout"
                            for row in raw)),
                        "cloud_memouts": int(sum(
                            isinstance(row[j], str) and row[j] == "memout"
                            for row in raw)),
                    })
        out[tag] = {"pairs": len(states), "states": tally(states),
                    "by_cloud": {name: tally(by[name]) for name in cloud_names}}
    return out, main_names, cloud_names


def main():
    rows = []
    ranked, main_names, cloud_names = analyse(True, rows)
    full, full_main, full_cloud = analyse(False)
    print("2021 cloud-main cross audit, window [30, 5000], epsilon 0")
    print(f"Ranked: {len(cloud_names)} cloud entries x {len(main_names)} main solvers")
    for tag in ("unknown", "at_cap"):
        print(f"Convention {tag}: {ranked[tag]['states']}")
        for name in cloud_names:
            print(f"  {name:16s} {ranked[tag]['by_cloud'][name]}")
    print("HC-inclusive sensitivity:",
          {tag: full[tag]["states"] for tag in ("unknown", "at_cap")})

    result_dir = ROOT / "results"
    result_dir.mkdir(exist_ok=True)
    out = {"ranked": {"main_solvers": len(main_names),
                      "cloud_entries": len(cloud_names), **ranked},
           "with_hc": {"main_solvers": len(full_main),
                       "cloud_entries": len(full_cloud), **full},
           "hc_main": sc2021.HC_MAIN, "hc_cloud": sc2021.HC_CLOUD}
    (result_dir / "cross2021.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")
    with (result_dir / "cross2021.csv").open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print("wrote results/cross2021.json and results/cross2021.csv")


if __name__ == "__main__":
    main()
