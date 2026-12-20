"""Direct checks at fixed p and q=5000 s, strict mean margins of one and two seconds.

Run python -B experiments/direct_fixed.py [--csv FILE] from the package root.
Input is the raw timing data. No frontier, quota or saved optimum is used.
For tasks failing the two-second margin even with full disclosure the
corresponding cost columns are -1. All costs count disclosed late successes.
"""
import argparse
import csv
from itertools import combinations
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from profiles import ROOT, S, H, load
from preset import C, P, branch, reuse, score, search
from two_blocks import two_blocks


def decision(t, p, lead, margin):
    """Column zero wins at p and column one wins at H."""
    floor = margin * len(t) * S
    room = lead - floor - 1
    assert min(room) >= 0
    lo, hi = search.release(t, C)
    ids = np.flatnonzero((lo < hi).ravel())
    m = len(ids)
    late = set(ids.tolist())
    costs = []
    for s, d in enumerate((p, H)):
        # Replace each omitted winner time by its upper endpoint, and
        # each omitted opponent time by its lower endpoint.
        adverse = np.where(ids % 2 == s, hi.ravel()[ids], lo.ravel()[ids])
        change = score(adverse, d) - score(t.ravel()[ids], d)
        costs.append(np.where(ids % 2 == s, change, -change))
    loss = np.array(costs)
    assert (loss >= 0).all()
    if (loss.sum(axis=1) <= room).any():
        return None

    def length(hidden):
        assert hidden <= late
        search.replay(lo, hi, t, (p, False), (H, False), late-hidden, margin)
        return m-len(hidden)

    # Generic branch solver with a single row per win. branch() repeats the
    # exclusion of one more omission with the rows and record order reversed.
    k = length(branch(ids, loss, room))
    rp, rq = [length(reuse(ids, loss, room, first)) for first in (0, 1)]

    # Each block can be empty. Sort by observed late time within solver.
    order = [sorted(np.flatnonzero(ids % 2 == s), key=lambda j: t.ravel()[ids[j]])
             for s in (0, 1)]
    a, b = [loss[:, idx].T.tolist() for idx in order]
    blocks, x, u, y, v = two_blocks(a, b, room.tolist())
    positions = order[0][x:x+u] + order[1][y:y+v]
    assert length(set(ids[positions].tolist())) == blocks
    assert 0 < k <= min(blocks, rp, rq) <= m
    return k, blocks, min(rp, rq), rp, rq


def rows():
    for year in range(2021, 2027):
        _, names, w = load(year)
        n = len(w)
        for p in P:
            x, y = (score(w, d).sum(axis=0) for d in (p, H))
            for i, j in combinations(range(len(names)), 2):
                gp, gq = int(x[j]-x[i]), int(y[i]-y[j])
                if gp*gq <= 0 or min(abs(gp), abs(gq)) <= n*S:
                    continue
                a, b = (i, j) if gp > 0 else (j, i)
                t = w[:, [a, b]]
                lead = np.array([abs(gp), abs(gq)], dtype=np.int64)
                first = decision(t, p, lead, 1)
                if first is None:
                    continue
                if min(lead) > 2*n*S:
                    second = decision(t, p, lead, 2)
                    assert second and second[0] >= first[0] and second[1] >= first[1]
                else:
                    second = (-1,)*5
                m = int(((C < t) & (t <= H)).sum())
                row = dict(year=year, i=i, j=j, p=p//S, n=n, A=a, B=b, m=m,
                           lead_p_us=lead[0], lead_q_us=lead[1])
                for margin, values in enumerate((first, second), 1):
                    for key, value in zip(('exact','blocks','reuse','reuse_p','reuse_q'), values):
                        row[key+str(margin)] = value
                yield row


def summary(data):
    for start, stop in ((2021, 2024), (2025, 2026)):
        for p in (1000, 2500, None):
            group = [r for r in data if start <= r['year'] <= stop and (not p or r['p']==p)]
            valid = [r for r in group if r['exact2'] >= 0]
            unchanged = [r for r in valid if r['exact2'] == r['exact1']]
            print(start, stop, p or 'both', 'n1', len(group), 'n2', len(valid),
                  'K1', sum(r['exact1'] for r in group),
                  'K2', sum(r['exact2'] for r in valid),
                  'K2=K1', len(unchanged),
                  'K2=K1<blocks2', sum(r['blocks2'] > r['exact1'] for r in unchanged),
                  'K2=K1<min(blocks2,reuse2)',
                  sum(min(r['blocks2'], r['reuse2']) > r['exact1'] for r in unchanged))


def main():
    if not __debug__:
        raise SystemExit('Enable assertions.')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--csv', type=Path, default=ROOT/'audit'/'direct_fixed.csv')
    args = ap.parse_args()
    with TemporaryDirectory() as tmp:
        so = Path(tmp)/'search.so'
        subprocess.run([os.getenv('CXX','c++'), '-std=c++17', '-O3', '-fPIC', '-shared',
                        str(ROOT/'par2'/'par2_search.cpp'), '-o', str(so)], check=True)
        search.init(so)
        data = list(rows())
    summary(data)
    args.csv.parent.mkdir(exist_ok=True, parents=True)
    with args.csv.open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)


if __name__ == '__main__':
    main()
