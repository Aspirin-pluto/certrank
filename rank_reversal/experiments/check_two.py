"""Exhaustive small-log checks of the two-solved-record bound.

Use check(scan) to test another implementation. The callback signature is
scan(cols, sites, ell, H, F) and rows in increasing h are (C, Q, R),
optionally followed by the count cap without the middle exchange.
Running this file compares the compiled scan to enumeration.
"""
from itertools import combinations, combinations_with_replacement
from random import Random


def _score(t, z, left):
    return t if t <= z - left else 2*z


def _sites(cols, ell, H, fixed):
    # Include the event at ell, both sides of later solves, and both H sites.
    knots = sorted({ell, H} | {t for v in cols for t in v if ell <= t <= H})
    sites = []
    for z in knots:
        for left in ((0,) if z == ell else (1, 0)):
            a, b = (sum(_score(t, z, left) for t in col) for col in cols)
            if a != b:
                sites.append((z, left, abs(a-b), int(b < a)))
    if fixed:
        if not sites or sites[-1][:2] != (H, 0):
            return []
        sites = [s for s in sites[:-1] if s[3] != sites[-1][3]] + sites[-1:]
    return sites


def _losses(late, site, ell, H):
    # Restore one omitted record to its adversarial value; compare scores
    # directly, without using any of the four group loss formulas.
    z, left, lead, winner = site
    delta = []
    for s, t in late:
        before = _score(t, z, left)
        if s == winner:
            delta.append(_score(H, z, left) - before)
        else:
            delta.append(before - _score(ell, z, left))
    assert all(t >= 0 for t in delta)
    return delta


def _all_sums(loss):
    values = [0]
    for v in loss:
        values += [x+v for x in values]
    return values


def _brute(cols, sites, ell, H, F):
    late = [(s, t) for s, v in enumerate(cols) for t in v if ell <= t <= H]
    m = len(late)
    C, Q, R, Z = ([F]*(m+1) for _ in range(4))
    raw = [F]*(m+1)
    only_e, only_d = [F]*(m+1), [F]*(m+1)
    prices = {s: _losses(late, s, ell, H) for s in sites}
    costs = {s: _all_sums(v) for s, v in prices.items()}
    for a, b in combinations(sites, 2):
        p, pl, gain, first = a
        q, ql, final, last = b
        if first == last:
            continue
        solved = 0
        early = 0
        d = 0
        na = nb = 0
        for l, (s, t) in enumerate(late):
            by_p = t <= p-pl
            na += by_p and s == first
            nb += by_p and s == last
            solved |= int(by_p) << l
            early |= int(by_p == (s == first)) << l
            if s == first and not by_p and t <= q-ql:
                if (q, ql) != (H, 0) or t <= H-p+ell:
                    d += 1

        # Record the two minima separately over all subsets for each h,e.
        # The subsets attaining them need not be identical.
        best = {}
        for hidden in range(1 << m):
            h = hidden.bit_count()
            e = (early & hidden).bit_count()
            x, y = costs[a][hidden], costs[b][hidden]
            strength = min(gain-x, final-y)
            Z[h] = max(Z[h], strength)
            if (hidden & solved).bit_count() <= 2:
                Q[h] = max(Q[h], strength)
            y_remaining = costs[b][hidden & ~early]
            if (h, e) in best:
                old_x, old_y = best[h, e]
                best[h, e] = min(x, old_x), min(y_remaining, old_y)
            else:
                best[h, e] = x, y_remaining

        for (h, e), (x, y) in best.items():
            cap = min(gain-x, final-y, (gain+final-y-e*(2*p-ell))//2)
            C[h] = max(C[h], cap)
            if min(na, e)+min(nb, h-e) > 2:
                raw[h] = max(raw[h], cap)
            if e > 2:
                only_e[h] = max(only_e[h], cap)
            if h-d > 2:
                only_d[h] = max(only_d[h], cap)
            R[h] = max(only_e[h], only_d[h])
    for h in range(m+1):
        assert Q[h] <= Z[h] <= max(Q[h], R[h]) <= C[h]
    return list(zip(C, Q, R, raw)), Z, only_e, only_d


def _examples():
    # H=20, ell=4. The optimum at h=3 can require e=3 or h-d=3.
    yield ([4, 4, 4, 4, 10, 40], [10]*6), 4, 20, 0, True
    yield ([4, 7, 16, 17, 40, 40], [5, 16, 18, 19, 20, 20]), 4, 20, 0, True
    # Ties, a failure, and the distinction between H- and H.
    yield ([2, 4, 12], [4, 6, 6]), 2, 6, 0, False
    pool = list(combinations_with_replacement([1, 2, 4, 6, 12], 3))
    for a, b in combinations(pool, 2):
        for fixed in (False, True):
            yield (list(a), list(b)), 2, 6, 0, fixed
    rng = Random(41387)
    for _ in range(200):
        H = rng.randrange(7, 21)
        ell = rng.randrange(2, H)
        pool = [1, ell-1, ell, ell+1, H-1, H, 2*H]
        n = rng.randrange(3, 6)
        cols = rng.choices(pool, k=n), rng.choices(pool, k=n)
        for fixed in (False, True):
            yield cols, ell, H, rng.randrange(3), fixed


def check(scan=None):
    profiles = rows = 0
    for index, (cols, ell, H, F, fixed) in enumerate(_examples()):
        sites = [s for s in _sites(cols, ell, H, fixed) if s[2] > F]
        if len({s[3] for s in sites}) < 2:
            continue
        expected, Z, only_e, only_d = _brute(cols, sites, ell, H, F)
        if index < 2:
            # Removing either of the two residual branches can break the bound.
            assert (expected[3][1], Z[3], only_e[3], only_d[3]) == (
                (0, 6, 6, 0), (4, 5, 0, 7))[index]
        if scan is not None:
            actual = [tuple(map(int, row)) for row in scan(cols, sites, ell, H, F)]
            if len(actual[0]) == 3:
                expected = [row[:3] for row in expected]
            assert actual == expected, (cols, sites, ell, H, F, actual, expected)
        profiles += 1
        rows += len(expected)
    assert profiles > 0 and rows > profiles
    print('PASS two-record bound:', profiles, 'small profiles,', rows,
          'omission counts,', 'with scan comparison' if scan else 'enumeration only')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    from tempfile import TemporaryDirectory
    import two_early
    with TemporaryDirectory() as tmp:
        two_early.init(two_early.build(tmp))
        check(two_early.scan)
