"""Independent PAR-2 feasibility checker with standard Python only."""

from collections import defaultdict
from decimal import Decimal
from itertools import combinations
from pathlib import Path
import argparse
import csv
import json

S = 10**6
START, C, H = 30 * S, 60 * S, 5000 * S
N = 400
T = S * N
DEN = 2 * N + 1


def read(root):
    """Select solver columns by position, dropping the 2021 incomplete entry."""
    for year, filename, cols in [
        (2021, "r_main.csv", slice(3, None)),
        (2022, "main-seq.csv", slice(4, None)),
        (2023, "results_main_detailed.csv", slice(1, -1)),
        (2024, "detailed_main.csv", slice(1, -1)),
    ]:
        with (root / "data/raw" / f"sc{year}" / filename).open(
            encoding="utf-8-sig"
        ) as f:
            src = csv.reader(f)
            names = next(src)[cols]
            rows = [r[cols] for r in src if r]

        def us(v):
            if v.strip() in ("timeout", "unverified"):
                return H + 1
            y = Decimal(v) * S
            if y == 2 * H:
                return H + 1
            assert 0 < y <= H and y == int(y), (v, year)
            return int(y)

        assert len(rows) == N
        d = [
            (k, list(map(us, col)))
            for k, col in zip(names, zip(*rows))
            if k != "CaDiCaL_Stability_HC"
        ]
        for i, j in combinations(range(len(d)), 2):
            yield (year, i, j), (d[i][0], d[j][0]), (d[i][1], d[j][1])


def sweep(a, b):
    """Total PAR-2 difference B minus A via event jumps and slope changes."""
    events = defaultdict(int)
    events[START] = events[H] = 0
    if any(C < t <= H for t in a + b):
        events[C + 1] = 0
    for sign, col in [(-1, a), (1, b)]:
        for t in col:
            if t <= H:
                events[t] += sign
    out = {}
    last = gap = slope = 0
    for t, delta in sorted(events.items()):
        gap += (t - last) * slope
        if t > START:
            out[t, True] = gap
        gap -= t * delta
        slope -= 2 * delta
        if t >= START:
            out[t, False] = gap
        last = t
    return out


def check(row, item, cols, curve):
    masked = {
        2 * i + j for j, col in enumerate(cols) for i, t in enumerate(col) if C < t <= H
    }
    assert len(masked) == int(row["m"])
    high = [[H if C < t <= H else t for t in col] for col in cols]
    low = [[C + 1 if C < t <= H else t for t in col] for col in cols]
    signs = sum(max(sweep(high[j], low[1 - j]).values()) > T for j in (0, 1))
    assert signs == int(row["initial_signs"])
    for j, direction in enumerate(["positive", "negative"]):
        extremum = (max if j == 0 else min)(curve.values())
        peaks = {p for p, v in curve.items() if v == extremum}
        first = min(peaks, key=lambda p: (p[1], p[0]))
        assert len(peaks) == int(row[["peak_p", "peak_q"][j]])
        assert sum((v if j == 0 else -v) > T for v in curve.values()) == int(
            row[direction + "_points"]
        )
        for kind in ["event_first", "peak", "free"]:
            rec = item[kind]
            k = rec["k"]
            ids = set(rec["disclosed"])
            assert ids <= masked and len(ids) == len(rec["disclosed"]) == k == int(
                row[kind]
            )
            witness = rec[direction]
            loc = (witness["event_us"], witness["left"])
            assert loc in curve
            if kind == "event_first":
                assert loc == first
            if kind == "peak":
                assert loc in peaks
            h = witness["budget_num"]
            assert h == loc[0] * DEN - int(loc[1]) and START * DEN <= h <= H * DEN

            def score(col):
                total = 0
                for r, v in enumerate(cols[col]):
                    if C < v <= H and 2 * r + col not in ids:
                        v = H if col == j else C + 1
                    total += v * DEN if v * DEN <= h else 2 * h
                return total

            assert score(1 - j) - score(j) == witness["gap_sum_num"] > T * DEN
    assert (
        0
        <= int(row["free"])
        <= int(row["peak"])
        <= int(row["event_first"])
        <= len(masked)
    )
    assert int(row["peak"]) - int(row["free"]) == int(row["saving"])


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument(
        "--results", type=Path, default=Path(__file__).resolve().parent / "results"
    )
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    with (args.results / "pairs.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with (args.results / "witnesses.jsonl").open(encoding="utf-8") as f:
        records = [json.loads(s) for s in f]
    assert len(rows) == len(records) == (8 if args.smoke else 1173)
    n = 0
    for key, names, cols in read(args.root):
        curve = sweep(*cols)
        if min(curve.values()) >= -T or max(curve.values()) <= T:
            continue
        row, item = rows[n], records[n]
        assert (row["A"], row["B"]) == names
        assert all(int(row[k]) == item[k] == v for k, v in zip(["year", "i", "j"], key))
        check(row, item, cols, curve)
        n += 1
        if args.smoke and n == 8:
            break
    assert n == len(rows)
    print(f"Verified {n} reversing pairs, {3 * n} disclosures, {6 * n} actual budgets.")


if __name__ == "__main__":
    main()
