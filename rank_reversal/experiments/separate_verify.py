#!/usr/bin/env python3
"""Exhaustively check the PAR-2 separation example for selected k.

Run with Python 3 and optionally list integer k values on the command line.
Each entry is either fixed at its true time or free in [low, H].
"""

import sys
from itertools import product


def check(k):
    if k < 1:
        raise ValueError("k must be at least 1")
    m = 2 * k + 1
    d = 10 * m**2
    n = 3 * d
    D = 2 * (2 * d - m - k)
    c = 2 * d * D
    x = (2 * k - 1) * D // 2
    y = (2 * k + 1) * D // 2
    z, remainder = divmod(m * c - k * x, 2 * d - m - k)
    low, X, Y, H = c + 1, c + x, c + y, c + z
    if remainder or not (c < low < X < Y < H):
        raise AssertionError("invalid event times")

    def site(h, left):
        def cost(t):
            return t if t < h or (t == h and not left) else 2 * h

        # B's total cost minus A's known solves and failures.
        base = n * cost(c) - 2 * d * cost(c // 2) - (d - m) * 2 * h
        return base, cost(X), cost(Y), cost(low), cost(H)

    # Between consecutive events [a,b), B's cost is constant and both
    # endpoint completions have nondecreasing A costs. A can win there
    # iff it wins at a, and B iff it wins strictly at the limit b-.
    # The same endpoint works for any two sets proving the same win.
    # Thus Separate needs no extra cut points inside these intervals.
    sites = [site(c, False)]
    for h in (low, X, Y, H):
        sites.extend((site(h, True), site(h, False)))

    assert z-m*D == 10*k*k+11*k+2 < D//2
    assert 2*m*z+5*d < c//2
    base, _, cy, _, hi = site(Y, False)
    assert base - (k+1)*cy - k*hi > n
    base, _, cy, lo, _ = site(Y-1, False)
    assert base - (k+1)*cy - k*lo < -n

    # Any disclosure is determined up to symmetry by its two counts.
    def choices():
        for i, j in product(range(k + 1), range(k + 2)):
            size = i + j
            hidden = m - size
            wins_a, wins_b = set(), set()
            for s, (base, cx, cy, lo, hi) in enumerate(sites):
                gap = base - i * cx - j * cy
                if gap - hidden * hi > n:
                    wins_a.add(s)
                if gap - hidden * lo < -n:
                    wins_b.add(s)
            yield size, wins_a, wins_b

    # Keep every site where either one-sided minimum can be attained.
    best_a = [m + 1] * len(sites)
    best_b = [m + 1] * len(sites)
    free = m + 1
    for size, A, B in choices():
        for s in A:
            best_a[s] = min(best_a[s], size)
        for s in B:
            best_b[s] = min(best_b[s], size)
        if A and B:
            free = min(free, size)
    ka, kb = min(best_a), min(best_b)
    pa = {s for s, v in enumerate(best_a) if v == ka}
    qb = {s for s, v in enumerate(best_b) if v == kb}
    # Allow any joint set at those sites, including larger one-sided proofs.
    separate = min(size for size, A, B in choices() if A & pa and B & qb)
    result = ka, kb, separate, free
    expected = k, k + 1, 2 * k + 1, k + 1
    if result != expected:
        raise AssertionError(f"k={k}: got {result}, expected {expected}")
    return result


if __name__ == "__main__":
    cases = list(map(int, sys.argv[1:])) or [*range(1, 21), 32, 64, 128, 256]
    print("k k+ k- Separate Free")
    for k in cases:
        print(k, *check(k))
