"""Minimum reversal certificates for solved count, in one O(n log n) sweep.

Run this file with Python 3.10+ for the self-tests. No external packages.
The complexity bound applies to minimum_certificate, in the arithmetic
model. The independent small-instance tests enumerate disclosure sets.
"""

from bisect import bisect_left, bisect_right
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, groupby, product
from math import inf
from random import Random
from typing import NamedTuple


class Certificate(NamedTuple):
    p: int | Fraction
    q: int | Fraction
    records: tuple[int, ...]


class _RangeMin:
    """Lazy range addition and leftmost minimum on a nonempty list.

    Each node stores (minimum value, leaf index). Adding infinity at
    one leaf permanently disables it, even under later negative updates.
    """

    def __init__(self, values):
        self.width = w = 1 << (len(values) - 1).bit_length()
        self.best = [(inf, w)] * (2 * w)
        self.lazy = [0] * (2 * w)
        for i, value in enumerate(values):
            self.best[w + i] = value, i
        for node in range(w - 1, 0, -1):
            self._pull(node)

    def _pull(self, node):
        self.best[node] = min(self.best[2 * node], self.best[2 * node + 1])

    def _apply(self, node, delta):
        value, index = self.best[node]
        self.best[node] = value + delta, index
        self.lazy[node] += delta

    def add(self, start, stop, delta):
        """Add delta on [start, stop), using half-open indices."""
        def update(node, lo, hi):
            if start <= lo and hi <= stop:
                self._apply(node, delta)
                return
            shift = self.lazy[node]
            if shift:
                self._apply(2 * node, shift)
                self._apply(2 * node + 1, shift)
                self.lazy[node] = 0
            mid = (lo + hi) // 2
            if start < mid:
                update(2 * node, lo, mid)
            if stop > mid:
                update(2 * node + 1, mid, hi)
            self._pull(node)

        if start < stop:
            update(1, 0, self.width)

    def minimum(self):
        return self.best[1]


def _sides(index, record):
    """Half-open supports of the first and second binary gains."""
    lower, true, upper = record
    late = (true, upper)
    early = (lower, true)
    return (late, early) if index % 2 == 0 else (early, late)


def _recover(records, p, q, r, s):
    shared, first, second = [], [], []
    for i, record in enumerate(records):
        (x0, x1), (y0, y1) = _sides(i, record)
        x = x0 <= p < x1
        y = y0 <= q < y1
        if x and y:
            shared.append(i)
        elif x:
            first.append(i)
        elif y:
            second.append(i)
    # After both demands have used as many common gains as possible,
    # unused shared records may still contribute to the larger demand.
    k = min(len(shared), max(r, s))
    chosen = shared[:k] + first[:max(0, r-k)] + second[:max(0, s-k)]
    return Certificate(p, q, tuple(chosen))


def minimum_certificate(rows, a, H, epsilon=0, *, improvements=None):
    """Return a minimum Certificate, or None if the realised table fails.

    Each row is (A, B), with each record a triple (lower, true, upper).
    Use nonnegative integers or Fractions, and math.inf for failure.
    Budgets range over [a, H]. The solved fraction must win strictly by
    more than epsilon in each direction. Record IDs are 2*i and 2*i+1
    for A and B on zero-based row i. Optionally supply a list to log
    every strict improvement as (p, q, size).

    Six sorted lists give all demands in O(n log n). Each record adds
    at most two range updates. Every q is disabled at most once, every
    p has one terminating test, and at most m+1 tests lower the incumbent.
    Only the final pair needs a scan to extract its records. Space is O(n).
    """
    records = [item for pair in rows for item in pair]
    n = len(records) // 2
    if not n or not 0 < a < H < inf or epsilon < 0:
        raise ValueError("Expected a nonempty table, 0 < a < H, epsilon >= 0")
    for lo, t, hi in records:
        if not (0 <= lo <= t <= hi and all(v <= H or v == inf for v in (lo, t, hi))):
            raise ValueError("Invalid runtime interval or realisation")
    m = sum(lo < hi for lo, _, hi in records)
    theta = (n * Fraction(epsilon)) // 1 + 1

    # Evaluate an event after processing all solves tied at that time.
    # Sorted grouping avoids a hashing assumption on the input numbers.
    times = [a, H] + [v for rec in records for v in rec if a <= v <= H]
    columns = [sorted(col) for side in (0, 1) for col in zip(*records[side::2])]
    P, Q, r, s = [], [], [], []
    for h, _ in groupby(sorted(times)):
        al, at, au, bl, bt, bu = (bisect_right(col, h) for col in columns)
        if at - bt >= theta:
            P.append(h)
            r.append(max(0, theta - au + bl))
        if bt - at >= theta:
            Q.append(h)
            s.append(max(0, theta - bu + al))
    if not P or not Q:
        return None

    # The weight at q is s(q) minus the number of active rectangles
    # containing q. Project the rectangle edges onto the eligible sites.
    changes = [[] for _ in range(len(P) + 1)]
    for index, record in enumerate(records):
        xs, ys = _sides(index, record)
        left, right = (bisect_left(P, v) for v in xs)
        start, stop = (bisect_left(Q, v) for v in ys)
        if left < right and start < stop:
            changes[left].append((start, stop, -1))
            changes[right].append((start, stop, 1))

    tree = _RangeMin(s)
    by_demand = sorted(range(len(Q)), key=s.__getitem__)
    d = m + 1
    for i, p in enumerate(P):
        for start, stop, delta in changes[i]:
            tree.add(start, stop, delta)
        while r[i] < d:
            value, j = tree.minimum()
            if r[i] + value >= d:
                break
            # Every active q has s(q) < d. Thus this pair improves d.
            d = max(r[i], s[j], r[i] + value)
            winner = (p, Q[j], r[i], s[j])
            if improvements is not None:
                improvements.append((p, Q[j], d))
            while by_demand and s[by_demand[-1]] >= d:
                gone = by_demand.pop()
                tree.add(gone, gone + 1, inf)
            # The former minimiser may now be disabled. Retest this p.

    result = _recover(records, *winner)
    assert len(result.records) == d
    return result


# The following oracle uses raw solved counts. It visits every integer
# budget for the integer test inputs and every disclosure set, and does
# not compute gains, event lists, rectangles, or demand bounds.
def _check(rows, a, H, epsilon=0, trace=None):
    records = [item for pair in rows for item in pair]
    uncertain = [i for i, (lo, _, hi) in enumerate(records) if lo < hi]
    limit = len(rows) * epsilon

    def wins(chosen):
        # For each direction choose the slow endpoints of the winning
        # solver and the fast endpoints of the other solver.
        slow = [t if i in chosen else hi for i, (_, t, hi) in enumerate(records)]
        fast = [t if i in chosen else lo for i, (lo, t, _) in enumerate(records)]
        def sites(side):
            return [h for h in range(a, H+1)
                    if sum(t <= h for t in slow[side::2])
                    - sum(t <= h for t in fast[1-side::2]) > limit]
        return sites(0), sites(1)

    best = inf
    for k in range(len(uncertain) + 1):
        for subset in combinations(uncertain, k):
            first, second = wins(subset)
            if first and second:
                best = min(best, k)
    result = minimum_certificate(rows, a, H, epsilon, improvements=trace)
    assert (result is None) == (best == inf), (rows, epsilon, result, best)
    if result is not None:
        p, q, selection = result
        assert len(selection) == len(set(selection)) == best
        assert set(selection) <= set(uncertain)
        first, second = wins(selection)
        assert p in first and q in second
    return result, 2 ** len(uncertain)


def _test_tree():
    rng = Random(2027)
    for size in (1, 2, 5, 16, 31, 65):
        values = [rng.randrange(10) for _ in range(size)]
        tree = _RangeMin(values)
        for step in range(200):
            start = rng.randrange(size)
            stop = rng.randrange(start + 1, size + 1)
            delta = rng.choice([-1, 1])
            if step % 20 == 0:
                stop, delta = start + 1, inf
            tree.add(start, stop, delta)
            for i in range(start, stop):
                values[i] += delta
            assert tree.minimum() == min((v, i) for i, v in enumerate(values))


def _test_sweep():
    # At p=3 the first two q sites have the same tree value. The first
    # needs two disclosures, the second just one. No other p is eligible.
    A = [(1, 2, 4)]*2 + [(2, 3, 4)] + [(3, 3, 3)]*3
    B = [(t, t, t) for t in (1, 2, 2, 4, 4, 4)]
    rows = list(zip(A, B))
    trace = []
    answer, _ = _check(rows, 1, 4, trace=trace)
    assert trace == [(3, 1, 2), (3, 2, 1)]
    assert answer == Certificate(3, 2, (4,))
    _check(list(zip(B, A)), 1, 4)
    _check(rows * 2, 1, 4, Fraction(1, 12))
    _check(rows * 2, 1, 4, Fraction(1, 6))
    scaled = [[tuple(Fraction(v, 3) for v in rec) for rec in row] for row in rows]
    assert minimum_certificate(scaled, Fraction(1, 3), Fraction(4, 3)) == (
        1, Fraction(2, 3), (4,))

    # Exhaust the two-row products on a tiny ordered time domain, with
    # successes at the horizon and intervals allowing failure.
    count = subsets = reversals = 0
    triples = list(combinations_with_replacement((1, 2, inf), 3))
    for aa, bb, cc, dd in product(triples, repeat=4):
        result, tested = _check([(aa, bb), (cc, dd)], 1, 2)
        count += 1
        subsets += tested
        reversals += result is not None
    print("Exhaustive products:", count, "reversing:", reversals, "subsets:", subsets)

    # Longer intervals, runs before a, equal events, and strict margins.
    rng = Random(2027)
    count = subsets = reversals = 0
    for _ in range(600):
        n = rng.randrange(2, 6)
        H = rng.randrange(3, 10)
        a = rng.randrange(1, H)
        domain = [*range(H+1), inf]
        def record():
            t = rng.choice(domain)
            if rng.randrange(4) == 0:
                return (t, t, t)
            return tuple(sorted((t, rng.choice(domain), rng.choice(domain))))
        rows = [(record(), record()) for _ in range(n)]
        eps = Fraction(rng.choice([0, 0, 1, 2, 3]), 2*n)
        result, tested = _check(rows, a, H, eps)
        count += 1
        subsets += tested
        reversals += result is not None
    print("Seeded products:", count, "reversing:", reversals, "subsets:", subsets)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run the tests with assertions enabled.")
    _test_tree()
    _test_sweep()
    print("PASS solved-count sweep")
