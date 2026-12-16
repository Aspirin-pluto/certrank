"""Direct fixed-budget one-cut check for the 2022--2024 cloud--main pairs.

For each pair and each fixed budget h in {30, 1000, 5000} seconds, compare
the endpoint sums of the two capped means.  A strict inequality on both
completed bounds certifies a winner (cloud=A or main=B); otherwise the pair
is undecided.  The resulting count of decided pairs is 268, 268 and 229.
Output: results/cross_onecut.csv.
"""
from pathlib import Path
import csv
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from cross_protocol import fixed_state, intervals, load_year, S  # noqa: E402

HORIZONS = (30, 1000, 5000)


def main():
    rows = []
    totals = {}
    for year in (2022, 2023, 2024):
        _, main, T, cloud, raw = load_year(year)
        (lc, uc), = intervals(year, raw).values()
        for h_sec in HORIZONS:
            h = h_sec * S
            count = {"A": 0, "B": 0, "R": 0, "?": 0}
            for j, cname in enumerate(cloud):
                for k, mname in enumerate(main):
                    st = fixed_state(lc[:, j], uc[:, j], T[:, k], T[:, k], h)
                    count[st] += 1
                    rows.append({"year": year, "horizon": h_sec,
                                 "cloud": cname, "main": mname, "state": st})
            totals[str(h_sec)] = totals.get(str(h_sec), [0, 0, 0, 0])
            for i, s in enumerate("ABR?"):
                totals[str(h_sec)][i] += count[s]
            print(year, h_sec, count)
    assert totals["30"][0] + totals["30"][1] == 268
    assert totals["1000"][0] + totals["1000"][1] == 268
    assert totals["5000"][0] + totals["5000"][1] == 229
    out = ROOT / "results"
    with (out / "cross_onecut.csv").open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print("totals", totals)
    print("wrote results/cross_onecut.csv")


if __name__ == "__main__":
    main()
