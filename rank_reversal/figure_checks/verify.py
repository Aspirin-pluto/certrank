"""Check the Satsuma diagram. Use --supplement PATH for the raw-score replay."""
import argparse
import csv
import json
import subprocess
import sys
from decimal import Decimal
from itertools import combinations
from pathlib import Path

if not __debug__:
    raise SystemExit("Run without -O to enable verification.")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--supplement", type=Path, help="Path to rank_reversal/")
root = parser.parse_args().supplement
d = json.loads((Path(__file__).resolve().parents[1] / "framework_src" / "data.json").read_text(), parse_float=Decimal)
S, n = 1_000_000, 400
p, q, first_tick, horizon = 80_740_000, 3_519_110_000, 60_000_001, 5_000_000_000
assert all(sum(row) == n for row in d["counts"])
for (_, late, _), (early, later) in zip(d["counts"], d["quotas"], strict=True):
    assert early[1] + later[1] == late
    assert all(0 <= k <= size for k, size in [early, later])
assert sum(row[1] for row in d["counts"]) == 304
assert d["quotas"] == [[[2, 9], [45, 148]], [[0, 2], [0, 145]]]
x = [v * S for v in d["loss"]]
assert len(x) == 9 and x == sorted(x) and all(v == int(v) for v in x)
f, g = 740_020_000, 343_950_047  # guaranteed leads f-W, g+W in total microseconds

if root:
    with (root / "data/raw/sc2026/scores.csv").open(newline="", encoding="utf-8") as stream:
        rows = [r for r in csv.DictReader(stream) if r["solverid"].endswith("[main]")]
    names = sorted({r["solverid"] for r in rows})
    A, B = [[int(Decimal(r["score"]) * S) for r in rows if r["solverid"] == names[i]]
            for i in (10, 9)]
    assert len(A) == len(B) == n
    for times, counts, quotas in zip((A, B), d["counts"], d["quotas"], strict=True):
        late = [t for t in times if first_tick <= t <= horizon]
        assert counts == [sum(t < first_tick for t in times), len(late),
                          sum(t > horizon for t in times)]
        assert [q0[1] for q0 in quotas] == [sum(t < p for t in late), sum(t >= p for t in late)]
    assert x == sorted(2*p - t for t in A if first_tick <= t < p)

    def cost(t, z):  # left limit of the event at z
        return t if t < z else 2*z

    def gap(z):
        return sum(cost(t, z) for t in B) - sum(cost(t, z) for t in A)

    assert sorted(t for t in A if p <= t <= horizon)[:45] == [v*S for v in d["later"]]
    other = sum(sorted(cost(t, q)-first_tick for t in A if p <= t <= horizon)[:45])
    assert f == gap(p) and g == -gap(q) - 2*(2*p-first_tick) - other
    assert min(f-x[8], g+x[8]+2*p-first_tick) > 1_354_000*n  # 46 hidden

pairs = {(i+1, j+1): x[i]+x[j] for i, j in combinations(range(9), 2)}
best = max(min(f-W, g+W) for W in pairs.values())
assert best == d["breakpoint"]*n*S == 541_420_000
for t in (1_352_000*n, int(best), 1_354_000*n):
    lo, hi = t+1-g, f-t-1
    if t == 1_352_000*n:
        assert (lo, hi) == (d["lo"], d["hi"])
    hits = [pair for pair, W in pairs.items() if lo <= W <= hi]
    assert hits == ([(7, 8)] if t < best else [])
    print(f"Margin {t/(S*n)}: W in [{lo}, {hi}] us, valid pairs {hits}")
for pair in ((6, 9), (7, 9), (7, 8)):
    W = pairs[pair]
    print(f"{pair}: W={W/S} s, guaranteed total leads {(f-W)/S}, {(g+W)/S} s")
if root:
    sys.stdout.flush()
    subprocess.run([sys.executable, "-B", "verify_switch.py"], cwd=root, check=True)
    print("PASS raw scores, all 36 choices in the illustrated split and optimality replay")
else:
    print("PASS arithmetic of the illustrated split only. Use --supplement PATH for optimality.")
