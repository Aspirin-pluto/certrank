"""Reproduce the Satsuma triangle from data.json. Use Python 3 with assertions on."""
import json
from decimal import Decimal
from itertools import combinations
from pathlib import Path

if not __debug__:
    raise SystemExit("Run without -O.")
d = json.loads((Path(__file__).resolve().parents[1] / "framework_src" / "data.json").read_text(), parse_float=Decimal)
S = 1_000_000
n = sum(d["counts"][0])
m = sum(row[1] for row in d["counts"])
assert (n, m) == (400, 304) and all(sum(row) == n for row in d["counts"])
assert d["quotas"] == [[[2, 9], [45, 148]], [[0, 2], [0, 145]]]
x = {r: v*S for r, v in enumerate(d["loss"], 1)}
assert len(x) == 9 and list(x.values()) == sorted(x.values())
assert all(v == int(v) for v in x.values())
x = {r: int(v) for r, v in x.items()}

# Total microseconds at p = 80.74^- and q = 3519.11^-, with 45 middle solves hidden.
f, g = 740_020_000, 343_950_047
Dp = 2*80_740_000 - 60_000_001
demands = (1_352_000*n, 1_354_000*n)  # each total lead must strictly exceed demand
W = {(r, s): x[r]+x[s] for r, s in combinations(x, 2)}
path = [(r, s) for r, s in W if r == 1 or s == 9]
assert (len(W), len(path)) == (36, 15)
print("Path in order:", *path)

# Mirror the midpoint probes in experiments/path_caps.cpp, excluding endpoint bounds.
lo, hi, probes = 0, len(path)-1, []
while lo < hi:
    mid = (lo+hi)//2
    probes.append(path[mid])
    if 2*W[path[mid]] < f-g:
        lo = mid+1
    else:
        hi = mid
print("Binary search:", *probes)
assert path[lo-1:lo+1] == [(6, 9), (7, 9)]

def flags(leads):
    return " ".join("     yes" if min(leads) > t else "      no" for t in demands)

print("\nSplit (2,0,45,0) | W and both leads in total microseconds")
print("r s   path           W     lead p     lead q    1.352    1.354")
scores = {}
for pair, w in W.items():
    r, s = pair
    tag = str(path.index(pair)+1) if pair in path else "off"
    a, b = f-w, g+w
    scores[pair] = min(a, b)
    print(f"{r} {s}    {tag:>3}   {w:9d}  {a:9d}  {b:9d} {flags((a,b))}")

# Replacing one early A solve with an unfinished B solve changes f and g by -Dp, +Dp.
other = {r: min(f-Dp-w, g+Dp+w) for r, w in x.items()}
assert max(other.values()) == 540_400_046
print("\nSplit (1,0,45,1) | best smaller lead:", max(other.values()), "us")
P = max(scores[k] for k in path)
Z = max(scores.values())
I = (f+g)//2
assert (P, Z, I) == (540_420_000, 541_420_000, 541_985_023)
assert Z == d["breakpoint"]*n*S
print("Exclusive mean cutoffs P, Z, I (s):", *(Decimal(v)/(n*S) for v in (P, Z, I)))

# The intersection of the crossing states hides rank 9 and the same 45 middle solves.
common = (f-x[9], g+Dp+x[9])
assert min(common) > max(demands)
print("46 hidden, split (1,0,45,0), rank 9 | total leads (us):", *common)
for t in demands:
    band = (t+1-g, f-t-1)
    if t == demands[0]:
        assert band == (d["lo"], d["hi"])
    hits = [k for k, w in W.items() if band[0] <= w <= band[1]]
    assert hits == ([(7, 8)] if t == demands[0] else [])
    assert not set(hits).intersection(path) and max(other.values()) <= t
    hidden = 47 if hits else 46
    print(f"{Decimal(t)/(n*S)} s | W in [{band[0]}, {band[1]}] us | "
          f"{len(hits)}/36 {hits}, 0/15 on path, 0/9 other split | disclose {m-hidden}")
print("PASS for the two remaining splits. Global screening requires verify.py --supplement PATH.")
