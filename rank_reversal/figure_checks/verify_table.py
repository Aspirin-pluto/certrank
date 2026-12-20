"""Check the numbers in the Satsuma diagram. Python 3.11+, standard library.
Usage: python -B figure_checks/verify_table.py .
The directory must contain results/, lp/, examples/ and verify_switch.py.
"""
import csv
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import subprocess
import sys

if not __debug__:
    raise SystemExit("Run Python without -O to enable verification.")
root = Path(sys.argv[1]).resolve()
unit = 400 * 10**6   # aggregate microseconds in one mean second for 400 instances
key = (2026, 9, 10)

def data(name):
    with (root / (name + ".csv")).open(newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)

def pair(row):
    return tuple(int(row[k]) for k in ["year", "i", "j"])

def selected(name):
    for r in data(name):
        if pair(r) == key and int(r.get("c", 60)) == 60:
            yield {k: int(v) for k, v in r.items()}

profiles = list(selected("results/tails_costs"))
path = list(selected("results/path_caps"))
lp = list(selected("lp/breaks"))
caps = list(selected("results/caps"))
def read_at(margin):
    total = Fraction(margin) * unit
    r, = (r for r in profiles if r["low"] <= total < r["high"])
    pathsize = min(p["m"] - p["h"] for p in path if total < p["path"])
    return r["tails"], r["kI"], pathsize, r["optimum"]

rows = [
    ("1.220", 257, 256, 256, 256), ("1.227", 257, 256, 257, 257),
    ("1.352", 258, 257, 258, 257), ("1.354", 258, 257, 258, 258),
    ("5.900", 288, 288, 288, 288), ("7.750", 293, 291, 291, 291),
]
for margin, *expected in rows:
    assert list(read_at(margin)) == expected
    print(margin, *expected)
assert read_at("1.35355") == (258, 257, 258, 258)
assert read_at("1.3535499975") == (258, 257, 258, 257)
window, = (r for r in selected("results/decision_windows") if r["kT"] == 258)
assert (window["low"], window["cutoff"], window["high"]) == (540420000, 541420000, 541985023)
assert any(p["h"] == 47 and p["path"] == window["low"] for p in path)
assert any(p["h"] == 47 and p["exact"] == window["cutoff"] and p["overlap"] == window["high"] for p in caps)
# The entire plotted x-range is interior to the constant five-value window.
for x in (Fraction("1.3519125") * unit, Fraction("1.35410625") * unit):
    assert window["low"] <= x < window["high"]
    r, = (row for row in profiles if row["low"] <= x < row["high"])
    c, = (row for row in lp if row["low"] <= x < row["high"])
    assert r["kc"] == r["kI"] == c["kI"] - int(x < c["split"]) == 257
print("Strict jump at", window["cutoff"] / unit, "mean seconds")
with (root / "data/raw/sc2026/scores.csv").open(newline="") as f:
    main = [r for r in csv.DictReader(f) if r["solverid"].endswith("[main]")]
names = sorted({r["solverid"] for r in main})
A, B = names[10], names[9]
clock = {s: sorted(int(Decimal(r["score"]) * 10**6) for r in main
                   if r["solverid"] == s) for s in (A, B)}
assert len(clock[A]) == len(clock[B]) == 400
start, end = 60000001, 5000000000
p, q = 80740000, 3519110000   # left limits
def cost(t, z):
    return t if t < z else 2*z
def lead(z):
    return sum(cost(t, z) for t in clock[B]) - sum(cost(t, z) for t in clock[A])
late = {s: [t for t in clock[s] if start <= t <= end] for s in (A, B)}
assert len(late[A]) + len(late[B]) == 304
assert lead(p) == 740020000 and -lead(q) == 6273050000
first = sorted(2*p-t for t in late[A] if t < p)
middle = sorted(cost(t, q) - start for t in late[A] if t >= p)[:45]
assert len(first) == 9 and sum(middle) == 5726139955
sums = [first[i-1]+first[j-1] for i,j in ((6,9), (7,8), (7,9))]
assert sums == [195650000, 198600000, 199600000]
assert [2*p-first[i-1] for i in (7,8)] == [62560000, 61800000]
g = -lead(q)-2*(2*p-start)-sum(middle)
theta = int(Fraction("1.352")*unit) + 1
lo, hi = theta-g, lead(p)-theta
assert (lo, hi) == (196849954,199219999)
assert sums[0] < lo <= sums[1] <= hi < sums[2]
assert min(lead(p)-sums[1], g+sums[1]) == window["cutoff"]
print("Total first losses in microseconds", sums, "target", lo, hi)
later = [r for r in data("results/heldout_exact") if int(r["initial_signs"]) == 0]
assert len(later) == 38 and sum(r["tails"] == r["free"] for r in later) == 35
all_pairs, = (r for r in data("results/decision_rates") if r["sample"] == "All")
assert int(all_pairs["pairs"]) == 102
assert [round(float(all_pairs[k]), 2) for k in
        ("d0_pct","shortest_improvement_pct","certified_pct")] == [72.65,27.18,99.83]
print("Free at one second: 35/38. Across 102 pairs: 72.65% + 27.18% = 99.83%.")
for name in ("verify_switch.py", "examples/verify.py"):
    out = subprocess.check_output([sys.executable, "-B", name], cwd=root, text=True)
    assert "PASS" in out
    print(name, "PASS")
print("PASS Satsuma example data")
