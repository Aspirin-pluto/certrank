"""Exact comparison of the two gain-prefix restrictions in the PAR-2 panel.

From the supplement root, run
    python -B experiments/prefix_sweep.py --workers 4
By default the script writes results/prefix_sweep.csv and prefix_witnesses.jsonl.
The search uses no Free/Reuse incumbent. Archived solutions enter only checks.

Cheap permits any first budget realising the global one-sided prefix minimum.
Sweep permits any first budget. Both try both orders, resolve first-prefix
gain ties in favour of the opposite win, then optimise the extension over the
entire budget window. Each first prefix must itself prove the first win.

For the common release, before the horizon the positive gain classes are
2h-l (unfinished loser), 2h-t (solved winner), t-l (solved loser) and zero.
Each half-open event piece has a fixed gain ordering including ties, also at
its terminal left limit. At H we evaluate the new ordering separately.
A valid prefix at any interior point works at one of the two ends by affinity.
For Cheap the prefix remains shortest there. For Sweep any surplus entries
can move to the extension, which cannot increase the final union size.
The analogous endpoint test for the second win uses the final union.

At a first prefix cutoff, all records above the cutoff are required. Among
the tied ones, exchanging for higher second gains never hurts, even when
a preferred record is already in the extension. Equivalently, when hiding
records we may keep the smallest second gains up to the tie quota and
combine them with all first-gain records below the cutoff. The cheapest
hidden prefix under the second allowance gives the maximum hidden count.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from window_round import ROOT, C, E, H, cases, problem


def families(first):
    """Return an earliest representative of each distinct prefix family.

    State 2 denotes mandatory disclosure, 1 a cutoff tie, and 0 an optional
    record. Equal families at different first budgets have identical optimal
    extension costs. Family identity includes the length k.
    """
    base, x, _, _ = first
    assert np.all(base <= 0)
    sorted_x = np.sort(x, axis=1)[:, ::-1]
    k = 1 + (np.cumsum(sorted_x, axis=1) + base[:, None] <= 0).sum(axis=1)
    assert np.all(k <= x.shape[1])
    cutoff = sorted_x[np.arange(len(x)), k-1]
    high = x > cutoff[:, None]
    tied = x == cutoff[:, None]
    state = (2 * high + tied).astype(np.uint8)
    unique = ((high | tied).sum(axis=1) == k)
    # When all tied records are used the whole prefix is mandatory.
    state[unique] = 2 * (high | tied)[unique]
    reps = {}
    for i, size in enumerate(k):
        reps.setdefault((int(size), state[i].tobytes()), i)
    rows = sorted(reps.values(), key=lambda i: int(k[i]))
    return k, state, rows


def union_lengths(y, allowance, state, k):
    """Optimal final sizes, one per second site, for this prefix family."""
    eligible = y[:, state == 0]
    if np.any(state == 1):
        # At most m-k minus the unrestricted optional records can stay
        # hidden among the tied ones. Taking the cheapest such records
        # leaves the largest possible slack for the second win.
        quota = y.shape[1] - k - eligible.shape[1]
        tied = y[:, state == 1]
        assert 0 < quota < tied.shape[1]
        cheap = np.sort(tied, axis=1)[:, :quota]
        eligible = np.concatenate((eligible, cheap), axis=1)
    assert eligible.shape[1] == y.shape[1] - k
    cost = np.sort(eligible, axis=1).cumsum(axis=1)
    return y.shape[1] - (cost < allowance[:, None]).sum(axis=1)


def ordered(first, second):
    """For one order return the optimum and witnesses under each restriction."""
    k, state, reps = families(first)
    _, y, allowance, _ = second
    kmin = int(k.min())
    short = [i for i in reps if k[i] == kmin]
    tie_count = sum(bool(np.any(state[i] == 1)) for i in short)
    best = (y.shape[1]+1, -1, -1, -1)
    cheap = best
    for i in reps:
        length = int(k[i])
        if length >= best[0]:
            break
        sizes = union_lengths(y, allowance, state[i], length)
        j = int(np.argmin(sizes))
        if sizes[j] < best[0]:
            best = (int(sizes[j]), i, j, length)
            if length == kmin:
                cheap = best
    assert best[0] <= cheap[0] <= y.shape[1]
    return cheap, best, (kmin, len(short), tie_count, len(reps))


def witness(choice, ids, h, left, sides, runs):
    """Construct and verify the chosen prefixes using ordinary rational budgets."""
    total, i, j, k, side = choice
    base, x, _, ix = sides[side]
    other, y, _, iy = sides[1-side]
    m = len(ids)
    order = np.lexsort((ids, -y[j], -x[i]))
    first = order[:k]
    residual = order[k:]
    rest = residual[np.lexsort((ids[residual], -y[j, residual]))]
    extra = rest[:total-k]
    chosen = np.concatenate((first, extra))
    assert base[i] + x[i, first].sum() > 0
    assert base[i] + x[i, first[:-1]].sum() <= 0
    assert other[j] + y[j, chosen].sum() > 0
    if len(extra):
        assert other[j] + y[j, chosen[:-1]].sum() <= 0
    assert len(set(chosen)) == len(chosen) == total
    assert 0 < k <= total <= m

    # Re-evaluate the raw PAR-2 sums with all endpoint values scaled by D.
    # Record indices are the original interleaved row IDs from the archive.
    D = 2*len(runs) + 1
    def budget(site):
        return int(h[site])*D-int(left[site])
    def verify_win(winner, v, prefix):
        hidden = (runs > C) & (runs <= H)
        hidden.flat[ids[prefix]] = False
        def cost(t):
            return np.where(t*D <= v, t*D, 2*v)
        def score(col, replacement):
            return int(cost(np.where(hidden[:, col], replacement, runs[:, col])).sum())
        lead = score(1-winner, C+1) - score(winner, H)
        assert lead > E*D
        return lead
    p, q = budget(ix[i]), budget(iy[j])
    lead1 = verify_win(side, p, first)
    lead2 = verify_win(1-side, q, chosen)

    # Check the prefix interpretation at the actual first budget, including
    # any gain ties at the boundary. The best k-1 list must fail there.
    t = runs.ravel()[ids]
    def cost(t):
        return np.where(t*D <= p, t*D, 2*p)
    g = np.where(ids%2 == side, cost(H)-cost(t), cost(t)-cost(C+1))
    assert np.all(g[first] == np.sort(g)[::-1][:k])
    assert lead1 - int(g[first[-1]]) <= E*D
    return dict(first_solver='AB'[side], first_num=p, second_num=q, denominator=D,
                first_ids=ids[first].tolist(), extra_ids=ids[extra].tolist(),
                first_lead_num=lead1, second_lead_num=lead2)


def evaluate(task):
    (year, i, j, t), row = task
    ids, h, left, a, b = problem(t)
    sides = (a, b)
    ca, wa, sa = ordered(a,b)
    cb, wb, sb = ordered(b,a)
    cheap = min((ca+(0,), cb+(1,)), key=lambda z: z[0])
    wide = min((wa+(0,), wb+(1,)), key=lambda z: z[0])
    evidence = dict(year=year, i=i, j=j)
    for label, choice in [('cheap', cheap), ('sweep', wide)]:
        evidence[label] = witness(choice, ids, h, left, sides, t)
    assert (sa[0], sb[0]) == (row['kpos'], row['kneg'])
    assert row['free'] <= wide[0] <= cheap[0] <= row['reuse']
    summary = dict(year=year, i=i, j=j, free=row['free'], reuse=row['reuse'],
                   cheap=cheap[0], sweep=wide[0], rounded=row['rounded'],
                   better_of_sweep_round=min(wide[0], row['rounded']),
                   cheap_a=ca[0], cheap_b=cb[0], sweep_a=wa[0], sweep_b=wb[0],
                   kpos=sa[0], kneg=sb[0], families_cheap=sa[1]+sb[1],
                   ambiguous_cheap=sa[2]+sb[2], families_sweep=sa[3]+sb[3])
    return summary, evidence


def selftest():
    """Check both restricted optima against enumeration with many cutoff ties."""
    rng = np.random.default_rng(17)
    for trial in range(140):
        m = 1 + trial%8
        def rows():
            raw = rng.integers(0, 4, size=(4,m))
            raw[:,0] += 1
            total = raw.sum(axis=1)
            base = -rng.integers(0, total)
            return base, raw, total+base, None
        f, g = rows(), rows()
        cheap, wide, stat = ordered(f,g)
        expected = []
        for i, x in enumerate(f[1]):
            k = next(z+1 for z,v in enumerate(np.sort(x)[::-1].cumsum()) if v+f[0][i]>0)
            for z in combinations(range(m), k):
                if x[list(z)].sum() != np.sort(x)[-k:].sum():
                    continue
                rem = [j for j in range(m) if j not in z]
                for count in range(m-k+1):
                    feasible = any(np.any(g[0]+g[1][:, list(z+tail)].sum(axis=1)>0)
                                   for tail in combinations(rem,count))
                    if feasible:
                        expected.append((k,k+count))
                        break
        assert stat[0] == min(z[0] for z in expected)
        assert cheap[0] == min(v for k,v in expected if k == stat[0])
        assert wide[0] == min(v for k,v in expected)


def main(workers, out):
    selftest()
    with (ROOT/'results/paired.csv').open() as f:
        keys = {(int(r['year']), int(r['i']), int(r['j'])):
                {k:int(v) for k,v in r.items()}
                for r in csv.DictReader(f) if r['initial_signs']=='0'}
    assert len(keys) == 280
    tasks = ((z,keys[z[:3]]) for z in cases() if z[:3] in keys)
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(evaluate, tasks))
    rows = [r for r,e in results]
    assert len(rows) == len(keys)
    out.mkdir(exist_ok=True, parents=True)
    with (out/'prefix_sweep.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (out/'prefix_witnesses.jsonl').open('w') as f:
        for r,e in results:
            f.write(json.dumps(e,separators=(',',':'))+'\n')
    for year in [2021,2022,2023,2024,None]:
        panel = [r for r in rows if year is None or r['year']==year]
        print('year',year or 'all','N',len(panel))
        for k in ['reuse','cheap','sweep','rounded','better_of_sweep_round','free']:
            print(k, sum(r[k] for r in panel),
                  'excess',dict(sorted(Counter(r[k]-r['free'] for r in panel).items())))
    print('Cheap minimum families',sum(r['families_cheap'] for r in rows),
          'with ambiguous cutoff',sum(r['ambiguous_cheap'] for r in rows))
    print('PASS full prefix comparison, ordinary-budget witnesses and tie tests')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--out', type=Path, default=ROOT/'results')
    opts = parser.parse_args()
    main(opts.workers, opts.out)
