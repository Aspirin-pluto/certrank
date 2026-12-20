"""Independent arithmetic check of the Satsuma example in Section 6.2.

Run with Python 3.10+ and one argument: the path to the 2026 scores.csv
in the supplement. No other data or third-party packages are used.
"""
from collections import Counter
import csv
from decimal import Decimal
from itertools import accumulate, combinations, product
from pathlib import Path
import sys

if not __debug__:
    sys.exit("Assertions are required. Please run without -O.")
if len(sys.argv) != 2:
    sys.exit("Usage: python3 check_satsuma.py /path/to/sc2026/scores.csv")

US, N = 1_000_000, 400
L, H = 60 * US + 1, 5000 * US
with Path(sys.argv[1]).open(encoding="utf-8", newline="") as f:
    rows = [r for r in csv.DictReader(f) if r["solverid"].endswith("[main]")]
names = sorted({r["solverid"] for r in rows})
assert names[9:11] == ["oertel_satsuma-lex-ae-kissat-mab[main]",
                      "oertel_satsuma-lex-kissat[main]"]
V, T = {}, {}
ids = []
for s in (9, 10):
    col = [r for r in rows if r["solverid"] == names[s]]
    ids.append({r["instanceid"] for r in col})
    raw = [Decimal(r["score"]) * US for r in col]
    assert len(raw) == len(ids[-1]) == N and all(t == int(t) for t in raw)
    V[s] = sorted(map(int, raw))
    T[s] = [t for t in V[s] if L <= t <= H]
    # Unique within each solver in these two columns, used for mask keys.
    assert len(set(T[s])) == len(T[s])
    counts = sum(t < L for t in V[s]), len(T[s]), sum(t > H for t in V[s])
    assert counts == {9: (92, 147, 161), 10: (92, 157, 151)}[s]
    print(s, names[s], "early/late/failed", counts, dict(Counter(r["status"] for r in col)))
assert ids[0] == ids[1]
J = [(s, t) for s in T for t in T[s]]
m = len(J)
assert m == 304

# (z, -1) keeps the pre-event solve set and evaluates its affine cost at z.
# (z, 0) includes solves at z. Times and total leads are integer microseconds.
sites = sorted({(t, side) for t in V[9] + V[10] + [L, H, 30 * US]
                for side in [-1, 0] if 30 * US <= t <= H and (t > 30 * US or side == 0)})


def cost(z, t):
    return t if (t, 0) <= z else 2 * z[0]


def replay(z, winner, hidden):
    """Directly sum all 800 costs after assigning the two adverse endpoints."""
    lead = 0
    for s in V:
        for t in V[s]:
            if (s, t) in hidden:
                t = H if s == winner else L
            lead += cost(z, t) * (-1 if s == winner else 1)
    return lead


def loss(z, winner, j):
    s, t = j
    if s == winner:
        return cost(z, H) - cost(z, t)
    return cost(z, t) - cost(z, L)


G = {z: replay(z, 10, set()) for z in sites}
losses = {z: [loss(z, 10 if G[z] > 0 else 9, j) for j in J] for z in sites}


def prefix(vals):
    return list(accumulate(sorted(vals), initial=0))


def walk(vals, k):
    """Generate path sums directly by moving each selected index in turn."""
    total = sum(vals[:k])
    path = [total]
    for r in range(k - 1, -1, -1):
        for j in range(r, len(vals) - k + r):
            total += vals[j + 1] - vals[j]
            path.append(total)
    return path


def tails(s, theta):
    """Fix the other solver, disclose a prefix of s, then a suffix."""
    ts = T[s]
    start = len(ts)
    for z in sites:
        total = G[z] * (1 if s == 10 else -1)
        if total < theta:
            continue
        count = len(ts)
        for t in reversed(ts):
            total -= loss(z, s, (s, t))
            if total < theta:
                break
            count -= 1
        start = min(start, count)
    best = 0
    for z in sites:
        total = G[z] * (1 if s == 9 else -1)
        if total < theta:
            continue
        h = 0
        for t in ts[start:]:
            total -= loss(z, 19 - s, (s, t))
            if total < theta:
                break
            h += 1
        best = max(h, best)
    return m - best


def passing(theta, h):
    """Yield every four-quota overlap at h, and whether the path or any set works."""
    sides = [[z for z in sites if G[z] * sign >= theta] for sign in [1, -1]]
    for a, b in product(*sides):
        p, q = sorted([a, b])
        A = 10 if p == a else 9
        X, Y = losses[p], losses[q]
        u, v = abs(G[p]) - theta, abs(G[q]) - theta
        # Necessary even for fractional choices, as each mass is at most one.
        if sum(sorted(x + y for x, y in zip(X, Y))[:h]) > u + v:
            continue
        assert p >= (L, 0)
        Xa, Xb, Ya, Yb = [], [], [], []
        for (s, t), x, y in zip(J, X, Y):
            if (t, 0) <= p:
                (Xa if s == A else Xb).append(x)
            else:
                (Ya if s == A else Yb).append(y)
        P, Q, R, S = map(prefix, [Xa, Xb, Ya, Yb])
        dp, dq = 2 * p[0] - L, cost(q, H) - L
        for i in range(min(len(Xa), h) + 1):
            if P[i] > u:
                break
            for j in range(min(len(Xb), h - i) + 1):
                low = P[i] + Q[j]
                if low > u:
                    break
                high = P[-1] - P[-1-i] + Q[-1] - Q[-1-j]
                if i * dp + j * dq > high + v:
                    continue
                blo = max(0, h - i - j - len(Ya))
                bhi = min(len(Yb), h - i - j, (u - low) // dp)
                for beta in range(blo, bhi + 1):
                    alpha = h - i - j - beta
                    left = i * dp + j * dq + R[alpha] + S[beta] - v
                    right = u - beta * dp
                    if max(left, low) > min(right, high):
                        continue
                    pathA, pathB = walk(sorted(Xa), i), walk(sorted(Xb), j)
                    path = [z + pathB[0] for z in pathA] + [pathA[-1] + z for z in pathB[1:]]
                    on_path = any(left <= w <= right for w in path)
                    feasible = on_path or any(
                        left <= sum(aa) + sum(bb) <= right
                        for aa in combinations(Xa, i) for bb in combinations(Xb, j))
                    yield p, q, A, (i, j, alpha, beta), left, right, on_path, feasible


def check_case():
    p, q = (80_740_000, -1), (3_519_110_000, -1)
    early = sorted([t for t in T[10] if (t, 0) <= p], reverse=True)
    later = [t for t in T[10] if (t, 0) > p]
    assert (len(early), len(later)) == (9, 148)
    assert sum((t, 0) <= p for t in T[9]) == 2
    assert (later[0], later[44]) == (85_560_000, 324_720_000)
    print("Ranked times (us)", early)
    print("First losses (us)", [loss(p, 10, (10, t)) for t in early])
    fixed = {(10, t) for t in later[:45]}
    W = {}
    for j, k in combinations(range(1, 10), 2):
        hidden = fixed | {(10, early[j - 1]), (10, early[k - 1])}
        w = 4 * p[0] - early[j - 1] - early[k - 1]
        l, r = replay(p, 10, hidden), replay(q, 9, hidden)
        assert (l + w, r - w) == (740_020_000, 343_950_047)
        W[(j, k)] = w, l, r
        if (j, k) in [(6, 9), (7, 8), (7, 9)]:
            print((j, k), "loss and two guaranteed leads (us)", w, l, r)
        if (j, k) == (7, 8):
            physical = replay((p[0]-1, 0), 10, hidden), replay((q[0]-1, 0), 9, hidden)
            events = replay((p[0], 0), 10, hidden), replay((q[0], 0), 9, hidden)
            assert physical == (541_419_990, 542_550_039)
            assert events == (460_680_000, -2_976_559_953)
            print("Actual leads 1 us before events (us)", physical)
            print("Actual leads exactly at events (us)", events)
    common = fixed | {(10, early[-1])}
    assert min(replay(p, 10, common), replay(q, 9, common)) > N * 1_354_000
    assert max(min(l, r) for w, l, r in W.values()) == 541_420_000
    # Check all later B choices, including tied zero second losses.
    choices = [t for t in T[9] if (t, 0) > p]
    assert len(choices) == 145 and sum(loss(q, 9, (9, t)) == 0 for t in choices) == 8
    best = max(min(replay(p, 10, h), replay(q, 9, h))
               for t in early for j in choices for h in [fixed | {(10, t), (9, j)}])
    assert best == 540_400_046
    print("Other split, 9 early x 145 later B choices, best smaller lead (us)", best)
    for eps in [1_352_000, 1_353_550, 1_354_000]:
        theta = N * eps + 1
        hits = [pair for pair, (w, l, r) in W.items() if min(l, r) >= theta]
        assert hits == ([(7, 8)] if eps == 1_352_000 else [])
        print("Margin (us)", eps, "early pairs in target", hits)


def check_table():
    # Check each proposed lower bound at k and k-1. Overlap at h+1 omissions
    # implies overlap at h by deleting one hidden run in the quota relaxation.
    # The explicit path provides an upper bound at k or k+1.
    table = [(1_220_000, 257, 256, 256, 256),
             (1_227_000, 257, 256, 257, 257),
             (1_352_000, 258, 257, 258, 257),
             (1_354_000, 258, 257, 258, 258),
             (5_900_000, 288, 288, 288, 288),
             (7_750_000, 293, 291, 291, 291)]
    for row in table:
        eps, _, k, _, _ = row
        theta = N * eps + 1
        kt = min(tails(9, theta), tails(10, theta))
        assert next(passing(theta, m - k + 1), None) is None
        overlaps = list(passing(theta, m - k))
        assert overlaps
        kp = k if any(case[-2] for case in overlaps) else k + 1
        if kp == k + 1:
            assert any(case[-2] for case in passing(theta, m - k - 1))
        optimum = k if any(case[-1] for case in overlaps) else k + 1
        assert row == (eps, kt, k, kp, optimum)
        print("Mean margin (us), Tails, kI, kP, k*", *row)
        if eps in (1_352_000, 1_354_000):
            assert len(overlaps) == 2
            assert sum(g >= theta for g in G.values()) == 554
            assert sum(-g >= theta for g in G.values()) == 10
            for p, q, a, split, lo, hi, path, feasible in overlaps:
                assert (p, q, a) == ((80_740_000, -1), (3_519_110_000, -1), 10)
                print("Of 5540 site pairs, overlap at", p, q, split, "target (us)", lo, hi,
                      "on path", path, "feasible", feasible)


if __name__ == "__main__":
    check_case()
    check_table()
    print("PASS")
