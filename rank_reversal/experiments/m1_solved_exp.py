"""Exact solved-count disclosure at a common 3,600-second release."""
import random
from itertools import combinations
from collections import Counter
import numpy as np
from m1_lib import (load_year, points_for, envelopes_and_gains, full_sides,
                    envelopes, release, S, replay, write_csv, OUT)


def choose(r, s, x, y):
    """Return a minimum set for two binary-gain rows, or None if infeasible."""
    x, y = np.asarray(x, bool), np.asarray(y, bool)
    both = np.flatnonzero(x & y)[:max(r, s)]
    need_x = max(0, r - len(both))
    need_y = max(0, s - len(both))
    add_x = np.flatnonzero(x & ~y)[:need_x]
    add_y = np.flatnonzero(y & ~x)[:need_y]
    if len(add_x) < need_x or len(add_y) < need_y:
        return None
    return np.concatenate((both, add_x, add_y))


def test_binary(smoke):
    rng = random.Random(17)
    cases = 0
    for m in range(1, 11):
        for _ in range(2 if smoke else 200):
            x = [rng.randrange(2) for _ in range(m)]
            y = [rng.randrange(2) for _ in range(m)]
            r = rng.randrange(0, sum(x)+2) if sum(x) else 0
            s = rng.randrange(0, sum(y)+2) if sum(y) else 0
            chosen = choose(r, s, x, y)
            best = None
            for k in range(m + 1):
                if any(sum(x[j] for j in ids) >= r and sum(y[j] for j in ids) >= s
                       for ids in combinations(range(m), k)):
                    best = k
                    break
            assert (len(chosen) if chosen is not None else None) == best
            cases += 1
    return cases


def solve(lo, hi, t):
    points = points_for(lo, hi, t, 'solved')
    gap = full_sides('solved', t, points)
    if gap.max() <= 0 or gap.min() >= 0:
        return None
    L, U = envelopes('solved', lo, hi, points)
    assert (L <= gap).all() and (gap <= U).all()
    pos, neg = bool(L.max() > 0), bool(U.min() < 0)
    if pos and neg:
        return points[[L.argmax(), U.argmin()]], [], pos, neg
    _, _, x, y, ids = envelopes_and_gains('solved', lo, hi, t, points)
    assert x.max(initial=0) <= 1 and y.max(initial=0) <= 1
    # Retain one free witness for an already forced direction.
    ps = [L.argmax()] if pos else np.flatnonzero(gap > 0)
    qs = [U.argmin()] if neg else np.flatnonzero(gap < 0)
    best = None
    for p in ps:
        for q in qs:
            r, s = max(0, 1 - int(L[p])), max(0, 1 + int(U[q]))
            subset = choose(r, s, x[p], y[q])
            assert subset is not None
            if best is None or len(subset) < len(best[1]):
                best = points[[p, q]], ids[subset].tolist(), pos, neg
    return best


def run(smoke=False):
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    cases = test_binary(smoke)
    counts = Counter()
    rows = []
    for year in (2021, 2022, 2023, 2024):
        names, w = load_year(year)
        l, u = release(w, 3600*S)
        for i, j in combinations(range(len(names)), 2):
            lo, hi, t = [z[:, [i,j]] for z in (l, u, w)]
            ans = solve(lo, hi, t)
            if ans is None:
                continue
            pts, ids, pos, neg = ans
            replay('solved', lo, hi, t, pts, ids)
            counts.update(pairs=1, forced=int(pos and neg), extra=len(ids))
            rows.append(dict(year=year, i=i, j=j, A=names[i], B=names[j],
                             pos=int(pos), neg=int(neg), exact=len(ids),
                             p_us=int(pts[0,0]), q_us=int(pts[1,0]),
                             ids=' '.join(map(str, sorted(ids)))))
    assert counts == dict(pairs=1669, forced=1664, extra=50)
    assert [(z['year'], z['i'], z['j'], z['exact']) for z in rows if z['exact']] == [
        (2022,18,22,15), (2023,9,22,13), (2023,11,22,8), (2023,11,40,6), (2023,22,38,8)]
    if not smoke:
        write_csv(OUT / 'solved.csv', rows)
    return dict(**counts, binary_checks=cases)


if __name__ == '__main__':
    print(run())
