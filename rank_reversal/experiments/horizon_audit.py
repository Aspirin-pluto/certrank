"""Cross-check the Horizon results against direct integer search and Free.

Run python -B experiments/horizon_audit.py from the experiment root.
Reads only the published result files. Widths are independently reconstructed
as unions of half-open integer intervals, without a margin grid or floating
point comparisons. A pair contributes its own normalized length to each mean.
"""
import csv
import json
from collections import defaultdict
from fractions import Fraction
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results"
UNIT = 1_000_000
ONE = 400 * UNIT
H = 5000 * UNIT


def key(row):
    return tuple(int(row[k]) for k in ("year", "i", "j"))


def rows(name):
    with (ROOT / (name + ".csv")).open(newline="") as f:
        yield from csv.DictReader(f)


def index(name, fields=None):
    data = {}
    for row in rows(name):
        pair = key(row)
        assert pair not in data
        data[pair] = {k: int(row[k]) for k in (fields or row)}
    return data


def union_width(bands):
    width = end = 0
    for lo, hi in sorted(bands):
        if hi > max(end, lo):
            width += hi - max(end, lo)
            end = hi
    return width


def audit_widths(pair, row, width, caps):
    m, f, r = row["m"], row["F"], row["R"]
    assert f < r and width["domain"] == r - f
    assert list(range(len(caps))) == [c["h"] for c in caps]
    assert all((c["m"], c["F"], c["R"]) == (m, f, r) for c in caps)
    cols = ("count", "overlap", "path", "exact", "tails")
    for c in caps:
        assert f <= c["tails"] <= c["exact"] <= c["overlap"] <= c["count"] <= r
        assert f <= c["basic"] <= c["path"] <= c["exact"]
    for col in cols:
        thresholds = [c[col] for c in caps]
        assert thresholds[0] == r and thresholds == sorted(thresholds, reverse=True)
        if f <= ONE < r:
            assert row[col] == m - max(c["h"] for c in caps if c[col] > ONE), (pair, col)
    # A strictly shorter list exists iff some h is feasible for the optimum
    # but not for Tails. Several values of h can witness the same margin.
    def gap(left, right):
        return union_width((c[left], c[right]) for c in caps)

    assert width["tail_shorter"] == gap("tails", "exact")
    assert width["tail_opt"] == r - f - width["tail_shorter"]
    assert width["tail_proven"] == r - f - gap("tails", "overlap")
    assert width["quota_tight"] == r - f - gap("exact", "overlap")
    assert width["count_tight"] == r - f - gap("exact", "count")
    assert width["path"] == r - f - gap("path", "overlap")
    assert width["excess"] == sum(c["exact"] - c["tails"] for c in caps)
    # Unresolved iff k_I = m-h and k_T = k_P = m-h+1 for some h >= 1.
    # At eta >= P_h, the half-interval bound already implies eta >= I_(h+1).
    bands = []
    for prev, c in zip(caps, caps[1:]):
        assert prev["path"] + c["path"] >= 2*c["overlap"]
        lo = max(c["path"], c["tails"])
        hi = min(c["overlap"], prev["tails"])
        if hi > lo:
            bands.append((lo, hi))
    assert width["tail_decided"] == r - f - union_width(bands)


def describe(tag, subset, domains, ref, widths):
    joint = [k for k in subset if not (ref[k]["public_early"] or ref[k]["public_final"])]
    optimal = [k for k in joint if ref[k]["tails"] == ref[k]["exact"]]
    changes = sum(ref[k]["exact"] > ref[k]["free"] for k in subset)
    transition = sum(ref[k]["free_public"] == 1 for k in joint)
    assert all(ref[k]["free_public"] in (0, 1) for k in joint)
    failed = sum(widths[k]["tail_shorter"] > 0 for k in optimal)
    ever = sum(widths[k]["tail_shorter"] > 0 for k in domains)
    print(tag, "at 1 s: Horizon costs more than Free", f"{changes}/{len(subset)}",
          "Horizon and Free totals", *(sum(ref[k][n] for k in subset) for n in ("exact", "free")))
    print("  Horizon joint with one public Free win", f"{transition}/{len(joint)}",
          "joint Peak, Tails, Horizon totals",
          *(sum(ref[k][n] for k in joint) for n in ("peak", "tails", "exact")))
    print("  Tails optimal", f"{len(optimal)}/{len(joint)}",
          "of these, suboptimal at another margin", f"{failed}/{len(optimal)}")
    print("  All joint domains: Tails suboptimal somewhere", f"{ever}/{len(domains)}")
    def pct(col):
        return sum(Fraction(widths[k][col], widths[k]["domain"]) for k in domains)*100/len(domains)
    print("  Mean domain percentages: " + ", ".join(
        f"{col}={float(pct(col)):.5f}" for col in ("tail_opt", "tail_proven", "tail_decided", "path")))
    return changes, len(joint), transition, len(optimal), failed, ever


def satsuma(ref, order):
    k = (2026, 9, 10)
    s = ref[k]
    assert (s["A"], s["B"], s["m"], s["peak"], s["tails"], s["exact"], s["free"]) == (
        9, 10, 304, 289, 293, 289, 254)
    def witness(name):
        with (ROOT / (name + ".jsonl")).open() as stream:
            return next(item for item in map(json.loads, stream) if key(item) == k)
    free = witness("heldout_witnesses")["free"]
    peak = witness("anchor_reference")["peak"]
    assert peak["negative"]["event_us"] == H and not peak["negative"]["left"]
    assert free["positive"]["left"] and peak["positive"]["left"] and free["negative"]["left"]
    assert peak["positive"]["event_us"] == free["positive"]["event_us"] == 3_519_110_000
    assert free["negative"]["event_us"] == 72_880_000
    assert len(peak["disclosed"]) == s["peak"] and len(free["disclosed"]) == s["free"]
    lead = (order[2026, 9] - order[2026, 10]) / ONE
    guaranteed = free["negative"]["gap_sum_num"] / (801*ONE)
    print("Satsuma (2026, 9, 10) at 1 s: Horizon 289, Tails 293, Free 254, 304 late solves.")
    print(f"  Solver 9 wins at 3519.11- s in both displayed lists. Solver 10 leads by {lead:.5f} s",
          f"at H in the full log and by at least {guaranteed:.5f} s at the Free witness near 72.88 s.")


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    horizon = index("anchored")
    ref = index("anchor_reference")
    free = index("heldout_exact", ("m", "free", "initial_signs"))
    widths = index("anchor_widths")
    order = {(int(row["year"]), int(row["index"])): int(row["total_par2_us"])
             for row in rows("anchor_order")}
    expected = {(y, i, j) for y, n in [(2025, 22), (2026, 19)]
                for i, j in combinations(range(n), 2)}
    assert set(horizon) == expected and len(expected) == 402
    assert set(ref) == {k for k, v in horizon.items() if v["R"] > ONE}
    assert len(ref) == 102 and set(ref) <= set(free)
    assert set(free) - set(ref) == {(2026, 13, 15), (2026, 16, 17)}
    assert set(widths) == {k for k, v in horizon.items() if v["R"] > v["F"]}
    assert len(widths) == 108
    for k, v in horizon.items():
        year, i, j = k
        a, b = order[year, i], order[year, j]
        assert a != b and v["winner"] == (i if a < b else j)
        assert v["R"] <= abs(a-b) and v["F"] == max(0, v["public_early"], v["public_H"])
        if k not in ref:
            assert v["initial_signs"] == v["exact"] == -1
            continue
        z = ref[k]
        assert z["B"] == v["winner"] and {z["A"], z["B"]} == {i, j}
        assert z["m"] == v["m"] == free[k]["m"]
        assert z["public_early"] == int(v["public_early"] > ONE)
        assert z["public_final"] == int(v["public_H"] > ONE)
        assert v["initial_signs"] == z["public_early"] + z["public_final"]
        assert z["exact"] == v["exact"] >= z["free"] == free[k]["free"]
        assert z["free_public"] == free[k]["initial_signs"]
        if not v["initial_signs"]:
            assert k in widths and z["tails"] == v["tails"]
    caps = defaultdict(list)
    for row in rows("anchor_caps"):
        caps[key(row)].append({k: int(v) for k,v in row.items()})
    assert set(caps) == set(widths)
    for k in widths:
        audit_widths(k, horizon[k], widths[k], caps[k])
    for year in (2025, 2026):
        describe(str(year), [k for k in ref if k[0] == year],
                 [k for k in widths if k[0] == year], ref, widths)
    changes, joint, transition, optimal, failed, ever = describe("All", ref, widths, ref, widths)
    assert changes == 72
    assert joint == 60 and transition == 24
    assert optimal == 52
    assert failed == 41
    assert ever == 88
    satsuma(ref, order)
    print("PASS unrestricted vs Horizon, fixed margin and continuous thresholds")


if __name__ == "__main__":
    main()
