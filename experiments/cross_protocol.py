"""Cloud--main comparisons at the official and extended horizons.

For 2021 we use the 45 ranked main solvers and six ranked cloud entries
(the released files also contain an unranked stability column and the
hors-concours ``mallobhc`` entry).  For 2022--2024 we use the released
main and cloud tables directly.  Each comparison is evaluated on the window
[30, h] at both h=1,000 s (cloud track limit) and h=5,000 s (main-track
limit and hypothetical extended cloud horizon).  Cloud timeout records get
[1000, 5000] before clipping to h; 2021 ``memout`` records are reported under
both the unknown and at-cap conventions.  The output is written to
results/cross_protocol.json and results/cross_protocol.csv.
"""
from pathlib import Path
import csv
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT / "code"))
from audit import H, S, load  # noqa: E402
from certrank.ticks import certify_ticks  # noqa: E402
import sc2021  # noqa: E402

START = 30 * S
CLOUD = sc2021.CLOUD_CAP
HORIZONS = (1000, 5000)
YEARS = (2021, 2022, 2023, 2024)


def tally(states):
    from collections import Counter
    c = Counter(states)
    return [c.get(s, 0) for s in "ABR?"]


def load_year(year):
    if year == 2021:
        keys, main, W = sc2021.load_main()
        ckeys, cloud, raw = sc2021.load_cloud()
        assert keys == ckeys
        T = np.minimum(W, H)
        return keys, main, T, cloud, raw
    keys, main, W = load(year)
    ckeys, cloud, V = load(year, 1)
    assert set(keys) == set(ckeys)
    V = V[[ckeys.index(k) for k in keys], :]
    return keys, main, np.minimum(W, H), cloud, V


def intervals(year, raw):
    if year == 2021:
        return {tag: sc2021.cloud_intervals(raw, memout_at_cap=(tag == "at_cap"))
                for tag in ("unknown", "at_cap")}
    V = raw
    lo = np.minimum(V, CLOUD)
    hi = np.where(V == 2 * CLOUD, H, V)
    return {"actual": (lo, hi)}


def main():
    rows = []
    out = {}
    for year in YEARS:
        keys, main, T, cloud, raw = load_year(year)
        ivs = intervals(year, raw)
        out[str(year)] = {"main_solvers": len(main), "cloud_entries": len(cloud),
                          "pairs": len(cloud) * len(main), "windows": {}}
        for h_sec in HORIZONS:
            h = h_sec * S
            out[str(year)]["windows"][str(h_sec)] = {}
            for tag, (lc, uc) in ivs.items():
                states = []
                non_a = []
                for j, cname in enumerate(cloud):
                    for k, mname in enumerate(main):
                        lo = np.column_stack((np.minimum(lc[:, j], h),
                                              np.minimum(T[:, k], h)))
                        hi = np.column_stack((np.minimum(uc[:, j], h),
                                              np.minimum(T[:, k], h)))
                        st = certify_ticks(lo, hi, START, h)
                        states.append(st)
                        rows.append({"year": year, "horizon": h_sec,
                                     "convention": tag, "cloud": cname,
                                     "main": mname, "state": st})
                        if st != "A":
                            non_a.append([cname, mname, st])
                out[str(year)]["windows"][str(h_sec)][tag] = {
                    "states": tally(states), "non_a": non_a}
                print(year, h_sec, tag, len(cloud), "x", len(main),
                      tally(states), "non-A", len(non_a))
    results = ROOT / "results"
    (results / "cross_protocol.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")
    with (results / "cross_protocol.csv").open(
            "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print("wrote results/cross_protocol.json and results/cross_protocol.csv")


if __name__ == "__main__":
    main()
