"""Reproduce the Tails excess in Section 6.2 from the per-pair cost profiles."""
import csv
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean

RESULTS = Path(__file__).resolve().parent / "results"
ONE_SECOND = 400 * 1_000_000  # total microseconds on 400 instances


def rows(stem):
    with (RESULTS / f"{stem}.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            r = {key: int(value) for key, value in row.items()}
            if r["year"] in (2025, 2026) and r["n"] == 400 and r["c"] == 60:
                yield (r["year"], r["i"], r["j"]), r


def check():
    if not __debug__:
        raise SystemExit("Enable assertions by running Python without -O.")
    series = defaultdict(list)
    for pair, interval in rows("tails_costs"):
        series[pair].append(interval)
    summary = dict(rows("tails_summary"))
    assert series.keys() == summary.keys() and len(series) == 102
    stats = {}
    fixed = {}
    for pair, intervals in series.items():
        intervals.sort(key=lambda r: r["low"])
        s = summary[pair]
        end = intervals[0]["low"]
        area = exact = peak = 0
        for r in intervals:
            assert r["low"] == end < r["high"], pair
            end = r["high"]
            length = end - r["low"]
            diff = r["tails"] - r["optimum"]
            assert diff >= 0, pair
            area += length * diff
            peak = max(peak, diff)
            if diff == 0:
                exact += length
            if r["low"] <= ONE_SECOND < end:
                fixed[pair] = r
        width = end - intervals[0]["low"]
        assert width == s["width"] and area == s["area"], pair
        assert peak == s["max_excess"] and exact == s["exact_width"], pair
        # Normalise within each pair first. Long domains get no extra weight.
        stats[pair] = Fraction(area, width), peak, Fraction(exact, width)

    assert len(fixed) == 38 and all(r["kc"] == r["optimum"] for r in fixed.values())
    assert sum(r["tails"] for r in fixed.values()) == 10731
    assert sum(r["optimum"] for r in fixed.values()) == 10724
    hits = [p for p, r in fixed.items() if r["optimum"] == r["tails"]]
    assert len(hits) == 35 and sum(stats[p][1] == 0 for p in hits) == 12
    assert sum(any(r["kc"] != r["optimum"] for r in series[p]) for p in fixed) == 26
    return stats


def report():
    stats = check()
    print("Sample   Pairs    Mean extra records    Maximum    Tails optimal")
    for year, n in ((2025, 76), (2026, 26), (None, 102)):
        sample = [v for p, v in stats.items() if year is None or p[0] == year]
        assert len(sample) == n
        excess, maxima, optimal = zip(*sample)
        print(f"{year or 'All':<8} {n:>5} {float(mean(excess)):>21.8f} "
              f"{max(maxima):>10} {float(mean(optimal)):>16.4%}")


if __name__ == "__main__":
    report()
    print("PASS  Cost profiles agree with the archived summaries and one-second totals.")
