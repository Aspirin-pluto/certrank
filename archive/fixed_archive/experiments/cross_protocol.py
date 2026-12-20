"""Cloud--main comparisons at fixed budgets and on the official window.

For 2021 we use the 45 ranked main solvers and six ranked cloud entries
(the released files also contain an unranked stability column and the
hors-concours ``mallobhc`` entry).  For 2022--2024 we use the released
main and cloud tables directly.

Two different objects are reported for every h in {1000, 5000}:
  * fixed  -- the capped means at the single budget h;
  * window -- the interval certificate on [30, h].

Cloud timeout records get [1000, 5000] before clipping to h; 2021
``memout`` records are reported under both the unknown and at-cap
conventions.  Internal cloud comparisons at fixed budgets are recorded too.

Output: results/cross_protocol.json and results/cross_protocol.csv.
"""
from collections import Counter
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
    c = Counter(states)
    return [c.get(s, 0) for s in "ABR?"]


def load_year(year):
    if year == 2021:
        keys, main, W = sc2021.load_main()
        ckeys, cloud, raw = sc2021.load_cloud()
        assert keys == ckeys
        return keys, main, np.minimum(W, H), cloud, raw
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


def fixed_state(a_lo, a_hi, b_lo, b_hi, h, e=0):
    """State of the single-budget comparison A versus B at cap h.

    The four arrays are per-instance intervals of A and B.  Returns A if
    B-A > e for every completion, B if B-A < -e for every completion, R if
    both signs are forced on different completions, and ? otherwise.
    """
    a_lo = np.minimum(a_lo, h).sum(axis=0)
    a_hi = np.minimum(a_hi, h).sum(axis=0)
    b_lo = np.minimum(b_lo, h).sum(axis=0)
    b_hi = np.minimum(b_hi, h).sum(axis=0)
    lower = b_lo - a_hi
    upper = b_hi - a_lo
    if lower.min() > e:
        return "A"
    if upper.max() < -e:
        return "B"
    if lower.max() > e and upper.min() < -e:
        return "R"
    return "?"


def main():
    rows = []
    out = {}
    for year in YEARS:
        keys, main, T, cloud, raw = load_year(year)
        ivs = intervals(year, raw)
        out[str(year)] = {"main_solvers": len(main), "cloud_entries": len(cloud),
                          "pairs": len(cloud) * len(main), "windows": {},
                          "fixed": {}}
        for h_sec in HORIZONS:
            h = h_sec * S
            out[str(year)]["windows"][str(h_sec)] = {}
            out[str(year)]["fixed"][str(h_sec)] = {}
            for tag, (lc, uc) in ivs.items():
                # Window [START, h] certificates.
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
                                     "kind": "window", "convention": tag,
                                     "cloud": cname, "main": mname, "state": st})
                        if st != "A":
                            non_a.append([cname, mname, st])
                out[str(year)]["windows"][str(h_sec)][tag] = {
                    "states": tally(states), "non_a": non_a}
                # Fixed-budget point/interval comparisons.
                fx = {"pairs": 0, "states": [0, 0, 0, 0], "non_a": []}
                for j, cname in enumerate(cloud):
                    for k, mname in enumerate(main):
                        st = fixed_state(lc[:, j], uc[:, j], T[:, k], T[:, k], h)
                        fx["pairs"] += 1
                        fx["states"][("ABR?").index(st)] += 1
                        if st != "A":
                            fx["non_a"].append([cname, mname, st])
                # Internal cloud order at the same fixed budget.
                cpairs = []
                for a in range(len(cloud)):
                    for b in range(a + 1, len(cloud)):
                        st = fixed_state(lc[:, a], uc[:, a], lc[:, b], uc[:, b], h)
                        cpairs.append([cloud[a], cloud[b], st])
                out[str(year)]["fixed"][str(h_sec)][tag] = {
                    "cloud_main": fx, "cloud_internal": cpairs}
                print(year, "fixed", h_sec, tag, "cloud*main", fx["pairs"],
                      fx["states"], "cloud pairs", len(cpairs),
                      tally(p[2] for p in cpairs))
            # The 30-second point is useful for checking the one-cut test.
            h30 = 30 * S
            for tag, (lc, uc) in ivs.items():
                fx30 = {"pairs": 0, "states": [0, 0, 0, 0], "non_a": []}
                for j, cname in enumerate(cloud):
                    for k, mname in enumerate(main):
                        st = fixed_state(lc[:, j], uc[:, j], T[:, k], T[:, k], h30)
                        fx30["pairs"] += 1
                        fx30["states"][("ABR?").index(st)] += 1
                        if st != "A":
                            fx30["non_a"].append([cname, mname, st])
                out[str(year)]["fixed"].setdefault("30", {})[tag] = {
                    "cloud_main": fx30, "cloud_internal": []}
                print(year, "fixed", 30, tag, "cloud*main", fx30["pairs"],
                      fx30["states"])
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
