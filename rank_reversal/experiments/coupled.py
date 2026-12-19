"""Check the two-class lower bound on the 280 common-checkpoint comparisons.

Run from the supplement root with python -B experiments/coupled.py --workers 4.
The bound starts from verified heuristic witnesses. The archived Free solutions
are consulted only afterward, to check equality and test one fewer disclosure.
"""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

import numpy as np

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / 'experiments'))
from window_round import C, H, cases, prefix, problem

LOW = C + 1
INF = 10**14  # Exceeds any sum for 800 records. Even 800*INF fits in int64.


def cumulative(x):
    return np.concatenate(([0], np.sort(x).cumsum()))


def verify(games, chosen):
    for _, gains, margin, _ in games:
        hidden = np.ones(gains.shape[1], dtype=bool)
        hidden[list(chosen)] = False
        assert np.any(gains[:, hidden].sum(1) < margin)
    return len(chosen)


def heuristics(ids, ticks, games):
    """Compute Reuse and Tails from the raw gains, trying both solver orders."""
    reuse, tails = [], []
    for s in (0, 1):
        b, X, u, _ = games[s]
        c, Y, v, _ = games[1 - s]
        first = prefix(b, X, set())
        reuse.append(verify(games, prefix(c, Y, first)))

        # All records of the other solver are fixed. Among the remaining
        # records X never increases with time and Y never decreases.
        order = np.flatnonzero(ids % 2 == s)
        order = order[np.argsort(ticks[order], kind='stable')]
        suffix = X[:, order[::-1]].cumsum(1)
        k = len(order) - int((suffix < u[:, None]).sum(1).max())
        middle = Y[:, order[k:]].cumsum(1)
        h = int((middle < v[:, None]).sum(1).max())
        chosen = set(range(len(ids))) - set(order[k:k + h])
        tails.append(verify(games, chosen))
    return min(reuse), min(tails)


class SitePairs:
    """One chronological order. The earlier winner is called A here."""

    def __init__(self, s, ids, ticks, ht, left, games):
        _, self.X, pos, ix = games[s]
        _, self.Y, neg, iy = games[1 - s]
        self.x, self.y = np.nonzero(ix[:, None] < iy[None, :])
        p = ht[ix[self.x]]
        q = ht[iy[self.y]]
        # A left-limit site uses the event tick in its penalty, but a
        # solve exactly at that tick is still unfinished.
        p0 = p - left[ix[self.x]]
        q0 = q - left[iy[self.y]]
        assert np.all(p0 >= LOW)
        self.u, self.v = pos[self.x] - 1, neg[self.y] - 1
        self.cap = 2 * p - LOW

        # E consists of A solves through p and B solves after p.
        self.E = self.X >= ht[ix, None]
        prices = np.sort(np.where(self.E, self.X, INF), axis=1)
        self.max_e = (prices.cumsum(1) < pos[:, None]).sum(1)[self.x]

        # For q below H, sorted Y in the complement R consists of A in
        # (p,q], then B through p in reverse order, then A beyond q.
        a, b = [np.sort(ticks[ids % 2 == t]) for t in (s, 1 - s)]
        self.pa, self.pb = np.r_[0, a.cumsum()], np.r_[0, b.cumsum()]
        self.na = np.searchsorted(a, p0, side='right')
        self.nb = np.searchsorted(b, p0, side='right')
        self.mid = np.searchsorted(a, q0, side='right') - self.na
        self.nr = len(a) - self.na + self.nb
        self.penalty = 2 * q
        # At H itself the two lists can interleave. Sort the raw Y values.
        self.final = np.flatnonzero(q0 == H)
        if len(self.final):
            prices = self.Y[self.y[self.final]]
            excluded = self.E[self.x[self.final]]
            z = np.sort(np.where(excluded, INF, prices), axis=1)
            self.final_bill = np.c_[np.zeros(len(z), dtype=np.int64), z.cumsum(1)]

    def remaining_bill(self, r):
        """Cheapest Y cost of r nonexceptional records at each site pair."""
        m = np.minimum(r, self.mid)
        n = np.minimum(r - m, self.nb)
        y = self.pa[self.na + m] - self.pa[self.na] - m * LOW
        y += n * self.penalty - self.pb[self.nb] + self.pb[self.nb - n]
        y += (r - m - n) * (self.penalty - LOW)
        j = self.final
        if len(j):
            y[j] = self.final_bill[np.arange(len(j)), r[j]]
        return y

    def test(self, h):
        """Number of surviving site pairs for three necessary conditions."""
        # Largest affordable e under X_E alone gives the smallest Y_R.
        r0 = np.maximum(0, h - self.max_e)
        bill = self.remaining_bill(np.minimum(r0, self.nr))
        testable = np.flatnonzero((r0 <= self.nr) & (bill <= self.v))
        coupled = strong = 0
        for j in testable:
            X, Y = self.X[self.x[j]], self.Y[self.y[j]]
            E = self.E[self.x[j]]
            u, v, cap = self.u[j], self.v[j], self.cap[j]
            # Independent check on every survivor using the raw gain arrays.
            xe, xr, yr = cumulative(X[E]), cumulative(X[~E]), cumulative(Y[~E])
            assert np.all(X[E] + Y[E] >= cap)
            assert yr[r0[j]] == bill[j]
            lo = max(0, h - len(yr) + 1)
            hi = min(h, int(np.searchsorted(xe, u, side='right')) - 1)
            assert hi == h - r0[j]
            e = np.arange(lo, hi + 1)
            r = h - e
            need = yr[r] + np.maximum(0, e * cap - u)
            # Check the minimum by both enumeration and slope changes.
            # Restricting X_E+X_R reduces the feasible e to a prefix.
            affordable = xe[e] + xr[r] <= u
            assert not np.any(affordable[1:] & ~affordable[:-1])
            for length in (len(e), int(affordable.sum())):
                if length:
                    last = lo + length - 1
                    count = np.searchsorted(np.diff(yr), cap, side='right')
                    points = (u // cap, u // cap + 1, h - count)
                    best = min(yr[h - t] + max(0, t * cap - u)
                               for t in (min(last, max(lo, z)) for z in points))
                    assert best == need[:length].min()
            coupled += int(np.any(need <= v))
            strong += int(np.any(affordable & (need <= v)))
        return np.array([len(testable), coupled, strong])


def evaluate(job):
    year, i, j, t = job
    ids, ht, left, a, b = problem(t)
    games = a, b
    ticks = t.ravel()[ids]
    m = len(ids)
    reuse, tails = heuristics(ids, ticks, games)
    d = min(reuse, tails)
    pairs = [SitePairs(s, ids, ticks, ht, left, games) for s in (0, 1)]
    visits = sum(len(p.x) for p in pairs)
    assert visits == len(a[2]) * len(b[2])
    cache = {}

    def counts(k):
        if k not in cache:
            cache[k] = sum(p.test(m - k) for p in pairs)
        return cache[k]

    # Start from a feasible disclosure count. Any shorter feasible set
    # could be padded to exactly one less than the current candidate.
    lower = d
    while lower and counts(lower - 1)[2]:
        lower -= 1

    # The archived solution plays no role in the search for the lower bound.
    row = dict(year=year, i=i, j=j, m=m, sites=visits, reuse=reuse,
               tails=tails, d=d, lower=lower, free=None)
    for label, k in [('reuse', reuse - 1), ('tails', tails - 1),
                     ('d1', d - 1), ('d2', d - 2), ('free', lower - 1)]:
        for name, value in zip(('separate', 'coupled', 'strong'), counts(k)):
            row[label + '_' + name] = int(value)
        assert (counts(k)[2] == 0) == (k < lower)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    def panel():
        for y,i,j,t in cases():
            _, _, _, a,b=problem(t)
            if max(a[0])<=0 and max(b[0])<=0:
                yield y,i,j,t
    jobs=list(panel())
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(evaluate, jobs))
    assert len(rows) == 280
    print("All lower bounds calculated before loading the reference solutions.")
    with (ROOT / 'par2/results/witnesses.jsonl').open() as f:
        evidence = {(r['year'], r['i'], r['j']): r['free'] for r in map(json.loads, f)}
    for row,(year,i,j,t) in zip(rows,jobs):
        archive=evidence[year,i,j]
        ids,_,_,a,b=problem(t)
        chosen=set(np.searchsorted(ids,archive['disclosed']))
        assert set(ids[list(chosen)])==set(archive['disclosed'])
        assert verify((a,b),chosen)==archive['k']==row['lower']
        row['free']=archive['k']
    with (ROOT / 'results/coupled.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for name in ('sites', 'reuse', 'tails', 'd', 'lower', 'free'):
        print(name, sum(r[name] for r in rows))
    for name in list(rows[0])[10:]:
        print(name, 'survivors', sum(r[name] for r in rows),
              'exclusions', sum(r[name] == 0 for r in rows))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    main()
