"""Independent checks of the fixed-count minimum-total criterion for PAR-2.

Run python3 -B check_frontier.py. Standard library only. The oracle enumerates
every hidden subset and recalculates adverse scores by moving hidden times to
endpoints. No solver code, profile data or generated tables are used.
"""
from collections import Counter, defaultdict
from itertools import combinations, combinations_with_replacement, product
from math import inf
from random import Random

A, B = range(2)


def done(t, site):
    z, left = site
    return t < z if left else t <= z


def cost(t, site):
    return t if done(t, site) else 2 * site[0]


def direct(cols, ell, H, site, winner):
    """Guaranteed leads for every hidden subset in a fixed bit order."""
    lead = sum((-1 if s == winner else 1) * cost(t, site)
               for s, col in enumerate(cols) for t in col)
    out = [lead]
    for s, col in enumerate(cols):
        for t in col:
            if ell <= t <= H:
                end = H if s == winner else ell
                change = (cost(end, site) - cost(t, site)) * (-1 if s == winner else 1)
                assert change <= 0
                out += [v + change for v in out]
    return out


def frontier(losses):
    """Smaller is better in either coordinate."""
    best_y = inf
    out = set()
    for x, y in sorted(set(losses)):
        if y < best_y:
            out.add((x, y))
            best_y = y
    return out


def bands(C, D):
    """Quotas permitting a strict inversion, from y values alone."""
    if not C or not D:
        return set()
    first = 1 + sum(v <= min(D) for v in C)
    last = len(C) + sum(v < max(C) for v in D) - 1
    return set(range(first, last + 1))


def check(cols, ell, H, counts):
    # Unequal column lengths can be padded with public failures. The checks
    # deliberately include site pairs with either observed lead nonpositive.
    late = [(s, t) for s, col in enumerate(cols) for t in col if ell <= t <= H]
    sites = [(z, left) for z in range(ell, H + 1) for left in (True, False)
             if z > ell or not left]
    tables = {(w, p): direct(cols, ell, H, p, w) for w in (A, B) for p in sites}
    counts['logs'] += 1
    counts['logs with last-tick solves'] += any(t == H for _, t in late)
    counts['logs with duplicate times'] += len(set(t for _, t in late)) < len(late)
    for p, q in combinations(sites, 2):
        first, second = tables[A, p], tables[B, q]
        endpoint = q == (H, False)
        # The two categories C and D for each class. Classification uses
        # status alone. The loss pairs are determined by the direct oracle.
        cats = {k: [] for k in ('EC', 'ED', 'RC', 'RD')}
        masks = Counter()
        for i, (s, t) in enumerate(late):
            if done(t, p):
                cat = 'EC' if s == A else 'RD'
            else:
                tie = not done(t, q) or t == H
                cat = ('RD' if tie else 'RC') if s == A else ('EC' if tie else 'ED')
            cats[cat].append(second[0] - second[1 << i])
            masks[cat] |= 1 << i
        emask = masks['EC'] | masks['ED']
        cells = defaultdict(list)
        for mask, (u, v) in enumerate(zip(first, second)):
            e = (mask & emask).bit_count()
            cells[e, mask.bit_count() - e].append(
                (first[0] - u, second[0] - v,
                 (mask & masks['ED']).bit_count(), (mask & masks['RD']).bit_count()))
        predicted = {}
        bad = {}
        for g in ('E', 'R'):
            C, D = cats[g + 'C'], cats[g + 'D']
            order = sorted([(v, 0) for v in C] + [(v, 1) for v in D])
            bad[g] = bands(C, D)
            for k in range(len(order) + 1):
                lo = max(0, k - len(C))
                hi = sum(is_d for _, is_d in order[:k])
                assert lo <= hi and (lo < hi) == (k in bad[g])
                predicted[g, k] = (lo, hi)
        unsafe_h = set()
        for (e, r), obs in cells.items():
            full = frontier((x, y) for x, y, _, _ in obs)
            total = min(x + y for x, y in full)
            cheapest = {(x, y) for x, y, _, _ in obs if x + y == total}
            safe = full == cheapest
            le, ue = predicted['E', e]
            lr, ur = predicted['R', r]
            assert safe == (le == ue and lr == ur), (cols, ell, H, p, q, e, r, full)
            if not safe:
                unsafe_h.add(e + r)
                assert min(y for x, y in full) < min(y for x, y in cheapest)
            assert endpoint or safe
            # With fixed D counts, retain all ties of the smallest total,
            # as obtained by taking the cheapest fixed-x entries.
            reduced = defaultdict(set)
            for x, y, u, v in obs:
                if le <= u <= ue and lr <= v <= ur:
                    reduced[u, v].add((x, y))
            assert len(reduced) == (ue-le+1)*(ur-lr+1)
            survivors = set()
            for pairs in reduced.values():
                best = min(x + y for x, y in pairs)
                survivors.update((x, y) for x, y in pairs if x + y == best)
            assert full == frontier(survivors)
            assert len({x + y for x, y in full}) <= len(reduced)
            counts['frontiers at H' if endpoint else
                   'frontiers at H-' if q == (H, True) else 'frontiers earlier'] += 1
            counts['frontiers requiring extra totals'] += not safe
        inversion = any(s != s2 and done(u, p) and not done(v, p) and
                        v < H and u + v > H + ell
                        for s, u in late for s2, v in late)
        assert bool(unsafe_h) == (endpoint and inversion)
        if unsafe_h:
            assert len(unsafe_h) == max(unsafe_h) - min(unsafe_h) + 1
        counts['site pairs'] += 1
        counts['subsets scored over site pairs'] += len(first)


def global_failure():
    """Check all h, both chronological orders, and both budget protocols."""
    cols = ((4, 4, inf), (5, 5, 5))
    ell, H = 2, 6
    late = [(s, t) for s, col in enumerate(cols) for t in col if ell <= t <= H]
    # All event sites plus extra integer sites, including pre-checkpoint ties.
    sites = [(z, left) for z in range(1, H+1) for left in (True, False)
             if z > 1 or not left]
    tables = {(w, p): direct(cols, ell, H, p, w) for w in (A, B) for p in sites}
    assert max(v[-1] for v in tables.values()) == 0
    for mode in ('Horizon', 'Free'):
        full, least = [0]*6, [0]*6
        for p, q in combinations(sites, 2):
            for w in (A, B):
                if mode == 'Horizon' and (q != (H, False) or w != A):
                    continue
                first, second = tables[w, p], tables[1-w, q]
                if min(first[0], second[0]) <= 0:
                    continue
                E = sum(1 << i for i, (s, t) in enumerate(late)
                        if (s == w) == done(t, p))
                cells = {}
                for mask, (a, b) in enumerate(zip(first, second)):
                    h, e = mask.bit_count(), (mask & E).bit_count()
                    full[h] = max(full[h], min(a, b))
                    # Maximising guaranteed sum minimises total loss.
                    candidate = (a+b, min(a, b))
                    if (h,e) not in cells or candidate > cells[h,e]:
                        cells[h,e] = candidate
                for (h, e), (_, score) in cells.items():
                    least[h] = max(least[h], score)
        assert full == [5, 4, 0, 0, 0, 0]
        assert least == [5, 3, 0, 0, 0, 0]
        print('PASS', mode, 'full', full, 'minimum total', least)


def main():
    if not __debug__:
        raise SystemExit('Enable assertions to run the tests.')
    counts = Counter()
    # Every pair of sorted columns of length three over the indicated grids.
    for ell, H in ((2, 3), (2, 4), (2, 5)):
        cols = list(combinations_with_replacement([*range(ell, H+1), inf], 3))
        for a, b in product(cols, repeat=2):
            check((a, b), ell, H, counts)
    print('PASS exhaustive logs', counts['logs'])
    rng = Random(2027035)
    for _ in range(150):
        ell = rng.randrange(2, 7)
        H = ell + rng.randrange(1, 8)
        n = rng.randrange(1, 6)
        grid = [1, *range(ell, H+1), H, inf]
        check(tuple(rng.choices(grid, k=n) for _ in range(2)), ell, H, counts)
    print('PASS 150 deterministic random logs')
    for k, v in sorted(counts.items()):
        print(k, v)
    global_failure()


if __name__ == '__main__':
    main()
