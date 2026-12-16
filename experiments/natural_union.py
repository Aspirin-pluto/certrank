"""Natural cloud--main archives: hidden reversals and query cost.

Each cloud run finished at its released cap or is unfinished at the cloud
limit.  We evaluate the window [30, 5000] seconds at epsilon 0 with a
completed truth: every unfinished cloud and main run is set to 5,000 seconds
(its upper interval endpoint).  For a hidden truth reversal the independent
minimal witnesses are compared with their union; whenever one side needs no
records the union is exactly optimal.  This is a natural counterpart to the
mixed-cap stress panels in results/long/.
"""
from pathlib import Path
from collections import Counter
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "experiments"))
from audit import H, S, load  # noqa: E402
from certrank.ticks import certify_ticks, gains, shortest  # noqa: E402
import sc2021  # noqa: E402

START = 30 * S


def tally(states):
    c = Counter(states)
    return {s: c.get(s, 0) for s in "ABR?"}


def analyse(year, ranked_only=True):
    if year == 2021:
        keys, main, W = sc2021.load_main(ranked_only=ranked_only)
        ckeys, cloud, raw = sc2021.load_cloud(ranked_only=ranked_only)
        assert keys == ckeys
        T = np.minimum(W, H)
        intervals = {tag: sc2021.cloud_intervals(raw, memout_at_cap=(tag == "at_cap"))
                     for tag in ("unknown", "at_cap")}
        truth_cloud = np.array(
            [[v if isinstance(v, int) else H for v in row] for row in raw],
            dtype=np.int64)
        horizon_truth = truth_cloud
    else:
        keys, main, W = load(year)
        ckeys, cloud, V = load(year, 1)
        assert set(keys) == set(ckeys)
        V = V[[ckeys.index(k) for k in keys], :]
        T = np.minimum(W, H)
        lc = np.minimum(V, 1000 * S)
        uc = np.where(V == 2000 * S, H, V)
        intervals = {"actual": (lc, uc)}
        horizon_truth = np.where(V == 2000 * S, H, V)

    out = {}
    for tag, (lc, uc) in intervals.items():
        archive = []
        hidden = []
        union_excess = 0
        for j, cname in enumerate(cloud):
            for k, mname in enumerate(main):
                lo = np.column_stack((lc[:, j], T[:, k]))
                hi = np.column_stack((uc[:, j], T[:, k]))
                t = np.column_stack((horizon_truth[:, j], T[:, k]))
                ar = certify_ticks(lo, hi, START, H)
                tr = certify_ticks(t, t, START, H)
                archive.append((ar, tr))
                if ar == "?" and tr == "R":
                    f, L, U, X, Y, ids = gains(lo, hi, t, START, H)
                    p = shortest(L, X, 0, ids)
                    q = shortest(-U, Y, 0, ids)
                    assert p is not None and q is not None
                    kl, ku = len(p), len(q)
                    union = set(p) | set(q)
                    # If a hidden reversal is one-sided, the non-empty
                    # single-sign witness is already optimal.  With coupled
                    # signs the union excess is reported only when the exact
                    # two-sided optimum is also computed (none occur here).
                    union_excess += len(union) - max(kl, ku)
                    hidden.append((cname, mname, kl, ku, len(ids)))
        coupled = [r for r in hidden if r[2] > 0 and r[3] > 0]
        one_sided = [r for r in hidden if (r[2] == 0) != (r[3] == 0)]
        assert not coupled, "coupled hidden reversals need an exact optimum"
        assert union_excess == 0, union_excess
        out[tag] = {
            "pairs": len(archive),
            "archive_truth": {"".join(k): v for k, v in Counter(archive).items()},
            "certified_reversals": sum(a == "R" and t == "R" for a, t in archive),
            "hidden_reversals": len(hidden),
            "one_sided_hidden": len(one_sided),
            "coupled_hidden": len(coupled),
            "union_minus_opt": union_excess,
            "examples": hidden[:3],
        }
    return out


def main():
    result = {}
    for year in (2021, 2022, 2023, 2024):
        result[str(year)] = analyse(year)
        if year == 2021:
            result[str(year)]["ranked_only"] = True
            print("2021", {tag: (v["certified_reversals"], v["hidden_reversals"],
                                 v["one_sided_hidden"], v["coupled_hidden"])
                           for tag, v in result[str(year)].items()
                           if isinstance(v, dict)})
        else:
            v = result[str(year)]["actual"]
            print(year, (v["certified_reversals"], v["hidden_reversals"],
                         v["one_sided_hidden"], v["coupled_hidden"]))
    result["hc_inclusive_2021"] = analyse(2021, ranked_only=False)
    (ROOT / "results" / "natural_union.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8")
    print("wrote results/natural_union.json")


if __name__ == "__main__":
    main()
