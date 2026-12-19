"""Prescribed extrema on the 2022 status-preserving mixed release, zero tolerance."""
from itertools import combinations
from collections import Counter
import numpy as np
from add_one import cover
from disclosure_checker import optimum, integer_checker
from m1_lib import (load_year, release_mask, points_for, envelopes_and_gains,
                    full_sides, replay, write_csv, OUT)


def prefix(g, r, fixed=()):
    chosen = set(fixed)
    needed = int(r) - sum(int(g[j]) for j in chosen)
    if needed <= 0:
        return chosen
    for j in np.argsort(-g, kind='stable'):
        if j in chosen:
            continue
        chosen.add(int(j))
        needed -= int(g[j])
        if needed <= 0:
            return chosen
    raise AssertionError('Infeasible demand')


def compare(check, x, y, r, s):
    p, q = prefix(x, r), prefix(y, s)
    independent = p | q
    reuse = min(prefix(y, s, p), prefix(x, r, q), key=len)
    rounded = reuse
    while len(rounded) >= 2:
        cand = cover(x, y, r, s, len(rounded) - 2)
        if cand is None:
            break
        assert len(cand) < len(rounded)
        rounded = cand
    exact = optimum(check, x, y, r, s, max(len(p), len(q)), len(rounded))
    assert len(exact) <= len(rounded) <= len(reuse) <= len(independent)
    assert len(rounded) - len(exact) <= 1
    return (dict(kp=len(p), kq=len(q), overlap=len(p & q)),
            dict(independent=independent, reuse=reuse, rounded=rounded, exact=exact))


def run(check, smoke=False):
    names, t = load_year(2022)
    l, u, _ = release_mask(t, 2022)
    rows = []
    totals, max_extra, matched = Counter(), Counter(), Counter()
    for i, j in combinations(range(len(names)), 2):
        lo, hi, truth = [v[:, [i, j]] for v in (l, u, t)]
        pts = points_for(lo, hi, truth, 'par2')
        gap = full_sides('par2', truth, pts)
        if gap.max() <= 0 or gap.min() >= 0:
            continue
        pts = pts[[gap.argmax(), gap.argmin()]]
        L, U, X, Y, ids = envelopes_and_gains('par2', lo, hi, truth, pts)
        r, s = max(0, 1 - int(L[0])), max(0, 1 + int(U[1]))
        meta, subsets = compare(check, X[0], Y[1], r, s)
        row = dict(year=2022, i=i, j=j, A=names[i], B=names[j],
                   p_us=int(pts[0, 0]), p_left=int(pts[0, 1]),
                   q_us=int(pts[1, 0]), q_left=int(pts[1, 1]), **meta)
        for key, subset in subsets.items():
            chosen = ids[sorted(subset)].tolist()
            budgets = replay('par2', lo, hi, truth, pts, chosen)
            extra = len(subset) - len(subsets['exact'])
            totals[key] += len(subset)
            max_extra[key] = max(max_extra[key], extra)
            matched[key] += int(extra == 0)
            row[key] = len(subset)
            row[key + '_ids'] = ' '.join(map(str, chosen))
        row.update(budgets)
        assert row['independent'] == row['kp'] + row['kq'] - row['overlap']
        rows.append(row)
        if smoke:
            break
    if not smoke:
        assert len(rows) == 643
        assert totals == dict(independent=148114, reuse=142111, rounded=140537, exact=140248)
        assert max_extra == dict(independent=37, reuse=14, rounded=1, exact=0)
        assert matched == dict(independent=11, reuse=141, rounded=354, exact=643)
        write_csv(OUT / 'par2_fixed.csv', rows)
    return dict(pairs=len(rows), totals=totals, max_extra=max_extra, matched=matched,
                overlap=sum(row['overlap'] for row in rows))


if __name__ == '__main__':
    with integer_checker() as checker:
        print(run(checker))
