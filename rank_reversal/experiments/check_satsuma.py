"""Recheck the Satsuma example directly from the 2026 score file.

Run with python -B experiments/check_satsuma.py.  Times and total leads
are in microseconds. A site (t, True) denotes the limit immediately before t.
"""
from decimal import Decimal
from pathlib import Path
import csv
import json

root = Path(__file__).resolve().parents[1]
S, H = 10**6, 5000 * 10**6
lo = 60 * S + 1
with (root / 'data/raw/sc2026/scores.csv').open() as f:
    rows = [r for r in csv.DictReader(f) if r['solverid'].endswith('[main]')]
solvers = sorted({r['solverid'] for r in rows})[9:11]
assert solvers == ['oertel_satsuma-lex-ae-kissat-mab[main]',
                   'oertel_satsuma-lex-kissat[main]']
ids = sorted({r['instanceid'] for r in rows})
scores = {(r['instanceid'], r['solverid']): int(Decimal(r['score']) * S)
          for r in rows}
times = [scores[i, s] for i in ids for s in solvers]
late = {j for j, t in enumerate(times) if lo <= t <= H}
assert len(times) == 800 and len(late) == 304
events = {30*S, lo, H} | {t for t in times if 30*S <= t <= H}
sites = [(t, l) for t in sorted(events) for l in (True, False)
         if t > 30*S or not l]


def cost(p, t):
    return t if t <= p[0] - p[1] else 2*p[0]


# Positive gap means solver 9 wins. Record 2r+s is solver 9+s on row r.
gap = {p: sum((2*(j % 2)-1)*cost(p, t) for j, t in enumerate(times))
       for p in sites}


def losses(p, s):
    return {j: (cost(p, H) - cost(p, times[j]) if j % 2 == s else
                cost(p, times[j]) - cost(p, lo)) for j in late}


def options(threshold, peak=False):
    out = []
    for s in (0, 1):
        sign = 1 - 2*s
        best = max(sign*v for v in gap.values())
        out.append([(p, sign*v - threshold - 1, losses(p, s))
                    for p, v in gap.items() if sign*v > threshold
                    and (not peak or sign*v == best)])
    return out


def cheapest(k, x):
    return sum(sorted(x)[:k])


def impossible(k, x, y, u, v, allowed):
    # Every common hidden set must fit the sum of the two allowances.
    return cheapest(k, (x[j]+y[j] for j in allowed)) > u+v


def check_one_second():
    with (root / 'results/heldout_witnesses.jsonl').open() as f:
        w, = (r for r in map(json.loads, f)
              if (r['year'], r['i'], r['j']) == (2026, 9, 10))
    T = 400*S
    p, q, end = (3519110000, True), (72880000, True), (H, False)
    assert (gap[p], -gap[q], -gap[end]) == (6273050000, 438930000, 62523640000)
    assert gap[p] == max(gap.values()) and gap[end] == min(gap.values())
    for name, site, h in [('peak', end, 15), ('free', q, 50)]:
        hidden = late - set(w[name]['disclosed'])
        assert len(hidden) == h
        assert gap[p] - sum(losses(p, 0)[j] for j in hidden) > T
        assert -gap[site] - sum(losses(site, 1)[j] for j in hidden) > T
    for name in ('reuse', 'tails', 'union', 'separate'):
        assert late - set(w[name]['disclosed']) == hidden
    assert hidden == {j for j in late if j % 2 and 75960000 <= times[j] <= 324720000}
    assert sum(j % 2 and q[0] <= times[j] < p[0] for j in late) == 131
    assert sum(losses(q, 1)[j] for j in hidden) == 0
    assert gap[p] - sum(losses(p, 0)[j] for j in hidden) == 454020050
    pos, neg = options(T, peak=True)
    for _, u, x in pos:
        for _, v, y in neg:
            assert impossible(16, x, y, u, v, late)
    # Exclude 51 hidden entries by the two-count test in chronological order.
    pos, neg = options(T)
    for a, u, x in pos:
        for b, v, y in neg:
            if impossible(51, x, y, u, v, late):
                continue
            if (a[0], -a[1]) < (b[0], -b[1]):
                t, winner, X, Y, U, V = a, 0, x, y, u, v
            else:
                t, winner, X, Y, U, V = b, 1, y, x, v, u
            E = {j for j in late if (j % 2 == winner) == (times[j] <= t[0]-t[1])}
            R = late-E
            for e in range(max(0, 51-len(R)), min(51, len(E))+1):
                first = cheapest(e, (X[j] for j in E)) + cheapest(51-e, (X[j] for j in R))
                second = cheapest(51-e, (Y[j] for j in R)) + max(0, e*(2*t[0]-lo)-U)
                assert first > U or second > V
    print('1 s: Peak 289, Free = Reuse = Tails = 254; 50 middle times free')


def check_higher_margin():
    T = 3100*S
    pos, neg = options(T)
    assert (len(pos), len(neg)) == (3, 332)
    sides = [{j for j in late if j % 2 == s} for s in (0, 1)]
    for _, u, x in pos:
        for _, v, y in neg:
            assert impossible(14, x, y, u, v, late)
            assert all(impossible(13, x, y, u, v, side) for side in sides)
    with (root / 'results/boundary_checks.csv').open() as f:
        row, = (r for r in csv.DictReader(f) if tuple(int(r[k]) for k in
                ('year', 'i', 'j', 'c', 'theta')) == (2026, 9, 10, 60, T+1))
    hidden = set(map(int, row['hidden'].split()))
    assert hidden <= late and len(hidden) == 13
    assert [len(hidden & side) for side in sides] == [8, 5]
    p, q = (3508620000, False), (H, False)
    assert (int(row['p']), int(row['q'])) == (801*p[0], 801*q[0])
    assert gap[p] - sum(losses(p, 0)[j] for j in hidden) > T
    assert -gap[q] - sum(losses(q, 1)[j] for j in hidden) > T
    # The first 12 late solves of solver 10 give the best one-solver size.
    block = sorted(sides[1], key=times.__getitem__)[:12]
    assert all(any(sum(x[j] for j in block) <= u for _, u, x in option)
               for option in (pos, neg))
    # Reproduce the two steps of Tails, scanning the blocks directly.
    sizes = []
    for s in (0, 1):
        order = sorted(sides[s], key=times.__getitem__)
        own, other = (pos, neg) if s == 0 else (neg, pos)
        start = next(i for i in range(len(order)+1)
                     if any(sum(x[j] for j in order[i:]) <= u for _, u, x in own))
        end = next(i for i in range(len(order), start-1, -1)
                   if any(sum(y[j] for j in order[start:i]) <= v for _, v, y in other))
        sizes.append(end-start)
    assert sizes == [8, 11]
    print('7.75 s: Free 291, best one-solver 292, Tails 293, 996 site pairs')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    check_one_second()
    check_higher_margin()
