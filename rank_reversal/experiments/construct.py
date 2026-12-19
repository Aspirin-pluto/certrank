"""Construct optimal lists from the raw main-track tables and the two-class bound.

Run from the supplement root with python -B experiments/construct.py --workers 4.
Only the raw competition tables are inputs. All record IDs refer to the original
pair, with solver columns numbered 0 and 1 on each zero-based row.
"""

import argparse
import csv
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / 'experiments'), str(ROOT / 'par2')]
from coupled import SitePairs, cumulative, verify
from window_round import C, cases, prefix, problem
import par2_exact as exact


def heuristics(ids, ticks, games):
    """Keep the actual lists, breaking ties by solver order."""
    reuse, tails = [], []
    for s in (0, 1):
        b, X, u, _ = games[s]
        c, Y, v, _ = games[1 - s]
        reuse.append(prefix(c, Y, prefix(b, X, set())))
        order = np.flatnonzero(ids % 2 == s)
        order = order[np.argsort(ticks[order], kind='stable')]
        suffix = X[:, order[::-1]].cumsum(1)
        k = len(order) - int((suffix < u[:, None]).sum(1).max())
        block = Y[:, order[k:]].cumsum(1)
        h = int((block < v[:, None]).sum(1).max())
        tails.append(set(range(len(ids))) - set(order[k:k + h]))
    return min(reuse, key=len), min(tails, key=len)


def survivors(pairs, h):
    """Return each surviving site pair and all admissible E counts."""
    for s, g in enumerate(pairs):
        r0 = np.maximum(0, h - g.max_e)
        bill = g.remaining_bill(np.minimum(r0, g.nr))
        for j in np.flatnonzero((r0 <= g.nr) & (bill <= g.v)):
            X, Y, E = g.X[g.x[j]], g.Y[g.y[j]], g.E[g.x[j]]
            xe, xr, yr = cumulative(X[E]), cumulative(X[~E]), cumulative(Y[~E])
            e = np.arange(max(0, h - len(yr) + 1), h - r0[j] + 1)
            r = h - e
            fits = ((xe[e] + xr[r] <= g.u[j]) &
                    (yr[r] + np.maximum(0, e * g.cap[j] - g.u[j]) <= g.v[j]))
            if fits.any():
                yield s, int(j), e[fits]


def greedy(X, Y, E, u, v, e, h):
    """Scan by Y, then X, then ID. Keep a record if the X budget still
    permits completion of both class quotas. The output lists hidden records.
    """
    # Pools hold a cheapest X completion of the still unfilled slots.
    order = np.lexsort((Y, X))
    pools = [set(order[~E[order]][:h - e]), set(order[E[order]][:e])]
    cost = sum(X[j] for pool in pools for j in pool)
    assert cost <= u
    hidden = []
    for j in np.lexsort((X, Y)):
        pool = pools[int(E[j])]
        if not pool:
            continue
        drop = j if j in pool else max(pool, key=lambda i: (X[i], Y[i], i))
        if cost + X[j] - X[drop] <= u:
            cost += X[j] - X[drop]
            pool.remove(drop)
            hidden.append(int(j))
    assert len(hidden) == h and X[hidden].sum() == cost <= u
    assert E[hidden].sum() == e
    return hidden if Y[hidden].sum() <= v else None


def exact_singleton(X, Y, u, v, base, out):
    """Build the existing exact solver only if greedy construction fails."""
    if not hasattr(exact, 'lib'):
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            so = Path(tmp) / 'par2_search.so'
            src = ROOT / 'par2/par2_search.cpp'
            subprocess.run([os.environ.get('CXX', 'c++'), '-O3', '-std=c++17',
                            '-shared', '-fPIC', str(src), '-o', str(so)], check=True)
            exact.init(so)
    return exact.solve(np.r_[u, X][None, :], np.r_[v, Y][None, :], base)


def solve(job):
    year, i, j, t, out = job
    ids, ht, left, a, b = problem(t)
    if np.any(a[0] > 0) or np.any(b[0] > 0):
        return None
    games = a, b
    ticks = t.ravel()[ids]
    m = len(ids)
    reuse, tails = heuristics(ids, ticks, games)
    best = min(reuse, tails, key=len)
    method = 'reuse' if best is reuse else 'tails'
    d = len(best)
    pairs = [SitePairs(s, ids, ticks, ht, left, games) for s in (0, 1)]
    tested = sum(len(g.x) for g in pairs)
    assert tested == len(a[2]) * len(b[2])

    # Find the smallest cardinality that the bound does not exclude.
    lower = d
    trace = []
    while lower:
        counts = sum(g.test(m - lower + 1) for g in pairs)
        trace.append(int(counts[2]))
        if not trace[-1]:
            break
        lower -= 1
    initial = list(survivors(pairs, m - d + 1)) if trace[0] else []
    assert len(initial) == trace[0]
    attempts = calls = 0
    if lower < d:
        target = list(survivors(pairs, m - lower))
        assert len(target) == trace[d - lower - 1]
        for s, pos, quotas in target:
            g = pairs[s]
            X, Y, E = g.X[g.x[pos]], g.Y[g.y[pos]], g.E[g.x[pos]]
            for e in quotas:
                attempts += 1
                hidden = greedy(X, Y, E, g.u[pos], g.v[pos], int(e), m - lower)
                if hidden is not None:
                    best = set(range(m)) - set(hidden)
                    method = 'greedy'
                    break
            if len(best) == lower:
                break

    # All improvements must survive the d-1 test by padding. If necessary,
    # search those singletons until the bound is met or all are exhausted.
    if len(best) > lower:
        for s, pos, _ in initial:
            g = pairs[s]
            X, Y = g.X[g.x[pos]], g.Y[g.y[pos]]
            calls += 1
            size, hidden, _ = exact_singleton(X, Y, g.u[pos], g.v[pos], m - len(best), out)
            if hidden is not None:
                best = set(range(m)) - set(hidden)
                assert lower <= len(best) == m - size
                method = 'exact'
            if len(best) == lower:
                break
    assert lower <= len(best) <= d

    # Replay at ordinary rational budgets, independently of the gain matrices.
    lo, hi = exact.release(t, C)

    def witness(chosen):
        verify(games, chosen)
        disclosed = sorted(int(ids[k]) for k in chosen)
        sites = []
        for base, gain, _, ix in games:
            margins = base + gain[:, sorted(chosen)].sum(1)
            pos = ix[margins.argmax()]
            sites.append((ht[pos], left[pos]))
        positive, negative = exact.replay(lo, hi, t, *sites, disclosed, 1)
        return dict(k=len(chosen), positive=positive, negative=negative, disclosed=disclosed)

    indices = []
    for s, pos, quotas in initial:
        g = pairs[s]
        indices.append([s, int(g.x[pos]), int(g.y[pos]), list(map(int, quotas))])
    record = dict(year=year, i=i, j=j, denominator=exact.DEN,
                  reuse=witness(reuse), tails=witness(tails), solution=witness(best),
                  survivors=indices, counts=trace)
    row = dict(year=year, i=i, j=j, m=m, sites=tested, reuse=len(reuse), tails=len(tails),
               d=d, lower=lower, optimum=len(best), survivors=len(initial),
               attempts=attempts, exact_calls=calls, method=method)
    return row, record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--out', type=Path, default=Path('results'))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    jobs = ((*z, args.out) for z in cases())
    with ProcessPoolExecutor(args.workers) as pool:
        rows = [result for result in pool.map(solve, jobs) if result is not None]
    assert len(rows) == 280
    with (args.out / 'construct.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0][0])
        writer.writeheader()
        writer.writerows(r for r, _ in rows)
    with (args.out / 'construct.jsonl').open('w') as f:
        for _, record in rows:
            f.write(json.dumps(record, separators=(',', ':')) + '\n')
    for name in ('sites', 'reuse', 'tails', 'd', 'lower', 'optimum', 'survivors',
                 'attempts', 'exact_calls'):
        print(name, sum(row[name] for row, _ in rows))
    for method in ('reuse', 'tails', 'greedy', 'exact'):
        print(method, 'solutions', sum(r['method'] == method for r, _ in rows))
    print('Matching lower bounds', sum(r['lower'] == r['optimum'] for r, _ in rows))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    main()
