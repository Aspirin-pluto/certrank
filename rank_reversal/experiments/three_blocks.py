"""Find the least number of hidden blocks up to three at exact fixed costs.

Run python -B experiments/three_blocks.py. Requires NumPy and profiles.py.
Sort each solver's eligible records by time, breaking ties by row number.
Blocks are contiguous segments in that order and may lie on either solver.
"""
import argparse
import csv
from collections import Counter
from pathlib import Path
import sys

import numpy as np

S = 10**6
H = 5000*S
ELL = 60*S+1


class Side:
    """Reverse B so first loss decreases and final loss increases on both."""
    def __init__(self, w, side, p):
        self.side = side
        ids = np.flatnonzero((w > ELL-1) & (w <= H))
        ids = ids[np.argsort(w[ids], kind='stable')]
        if side:
            ids = ids[::-1]
        t = w[ids]
        self.ids = 2*ids+side
        self.n = len(ids)
        first = np.where(t <= p, t, 2*p)
        x, y = (first-ELL, H-t) if side else (2*p-first, t-ELL)
        assert (np.diff(x) <= 0).all() and (np.diff(y) >= 0).all()
        self.cost = np.column_stack((x, y, x+y))
        self.pref = np.vstack((np.zeros(3, dtype=np.int64), self.cost.cumsum(axis=0)))
        self.lower = np.vstack((np.zeros(3, dtype=np.int64),
                                np.sort(self.cost, axis=0).cumsum(axis=0)))
        self.windows = {}

    def at(self, n):
        if n not in self.windows:
            self.windows[n] = self.pref[n:]-self.pref[:self.n+1-n]
        return self.windows[n]

    def get(self, i, n):
        return self.ids[i:i+n].tolist()


def pair(a, b, h, room, begin=0):
    """Two nonempty blocks, possibly on the same side, starting at >= begin.

    For each first block the last second start satisfying the final allowance
    has smallest first loss. In the same-side case require a gap of one.
    """
    if h < 2:
        return None
    if a is b and (h+1 > a.n-begin or (a.lower[h] > room).any()):
        return None
    for i in range(max(1, h-b.n), min(h, a.n-begin+1)):
        j = h-i
        if (a.lower[i]+b.lower[j] > room).any():
            continue
        u = a.at(i)
        v = b.at(j)
        pos = np.searchsorted(v[:, 1], room[1]-u[:, 1], side='right')-1
        low = np.arange(len(u))+i+1 if a is b else 0
        valid = (pos >= low) & (u[:, 0]+v[pos, 0] <= room[0])
        found = np.flatnonzero(valid[begin:])
        if len(found):
            s = int(found[0])+begin
            return a.get(s, i)+b.get(pos[s], j)
    return None


def solve(a, b, h, room):
    if h == 0:
        return [], 0
    for side in (a, b):
        if h <= side.n:
            ix = np.flatnonzero((side.at(h) <= room).all(axis=1))
            if len(ix):
                return side.get(ix[0], h), 1
    for c, d in ((a, b), (a, a), (b, b)):
        result = pair(c, d, h, room)
        if result is not None:
            return result, 2
    # Every triple consists of an isolated block on one side plus two
    # blocks on the other, or a first block and two later on the same side.
    for c, d in ((a, b), (b, a), (a, a), (b, b)):
        for k in range(max(1, h-d.n+1), min(h-1, c.n+1)):
            if c is d and (h+2 > c.n or (c.lower[h] > room).any()):
                continue
            options = np.flatnonzero((c.at(k)+d.lower[h-k] <= room).all(axis=1))
            for s in options:
                begin = s+k+1 if c is d else 0
                other = pair(d, d, h-k, room-c.at(k)[s], begin)
                if other is not None:
                    return c.get(s, k)+other, 3
    return None, -1


def raw(t, p, hidden):
    """Score the opposite adverse completions using the unmodified raw times."""
    leads = []
    for s, d in enumerate((p, H)):
        filled = t.copy()
        for r in hidden:
            filled.flat[r] = H if r % 2 == s else ELL
        charge = np.where(filled <= d, filled, 2*d)
        leads.append(int((charge[:, 1-s]-charge[:, s]).sum()))
    return leads


def verify(t, p, hidden, h, threshold, blocks):
    assert len(set(hidden)) == len(hidden) == h
    assert all(0 <= i < t.size and ELL <= t.flat[i] <= H for i in hidden)
    lengths = []
    for s in (0, 1):
        ordered = sorted((v, 2*r+s) for r,v in enumerate(t[:, s]) if ELL <= v <= H)
        bits = [rid in hidden for v, rid in ordered]
        lengths.append(sum(now and not prev for now, prev in zip(bits, [False]+bits)))
    assert sum(lengths) == blocks
    scores = raw(t, p, hidden)
    assert min(scores) > threshold
    return lengths+scores


def selftest():
    """Cross-check each reported minimum against tiny exhaustive subsets."""
    from itertools import combinations
    from random import Random
    rng = Random(47211)
    for trial in range(1000):
        p = rng.choice((1000, 2500))*S
        def sample():
            return np.array(rng.choices([ELL, ELL, 80*S, p, p+1, 3900*S, H],
                                        k=rng.randrange(1, 7)), dtype=np.int64)
        a, b = [Side(sample(), s, p) for s in (0, 1)]
        n = a.n+b.n
        h = rng.randint(0, n)
        costs = np.vstack((a.cost, b.cost))
        cap = costs[rng.sample(range(n), h)].sum(axis=0)[:2] if h else np.zeros(2, dtype=np.int64)
        cap = np.maximum(cap+rng.choice([-1,0,0,1,100000]), 0)
        best = 4
        for subset in combinations(range(n), h):
            if any(costs[list(subset)].sum(axis=0)[:2] > cap):
                continue
            count = sum(i == a.n or i-1 not in subset for i in subset)
            best = min(best, count)
        hidden, count = solve(a, b, h, np.array([*cap, cap.sum()]))
        assert count == (best if best <= 3 else -1), (trial, h, best, count)
    print('PASS 1000 exhaustive small comparisons')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument('--input', type=Path)
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root/'experiments'))
    from profiles import load
    with (args.input or root/'audit/direct_fixed.csv').open() as f:
        data = [{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)]
    selftest()
    profiles = {y:load(y)[2] for y in sorted({r['year'] for r in data})}
    rows = []
    for row in data:
        y,i,j,p,A,B,m = [row[k] for k in ('year','i','j','p','A','B','m')]
        t = profiles[y][:, [A,B]]
        lead = raw(t, p*S, [])
        assert {A,B} == {i,j} and len(t) == row['n']
        assert lead == [row['lead_p_us'], row['lead_q_us']]
        a, b = [Side(t[:,s], s, p*S) for s in (0,1)]
        assert a.n+b.n == m
        for z in (1,2):
            k = row['exact'+str(z)]
            if k == -1:
                assert min(lead) <= z*len(t)*S
                continue
            cap = np.array(lead)-z*len(t)*S-1
            room = np.array([*cap, cap.sum()])
            hidden, count = solve(a,b,m-k,room)
            if hidden is not None:
                na,nb,gp,gq = verify(t,p*S,hidden,m-k,z*len(t)*S,count)
                assert (max(na,nb) <= 1) == (row['blocks'+str(z)] == k)
            else:
                na = nb = gp = gq = -1
                print('Unresolved', y,i,j,p,z,k,flush=True)
            rows.append(dict(year=y,i=i,j=j,p=p,A=A,B=B,m=m,margin=z,exact=k,
                             one_per_side=row['blocks'+str(z)],min_blocks=count,
                             A_blocks=na,B_blocks=nb,lead_p_us=gp,lead_q_us=gq,
                             hidden_ids=' '.join(map(str,sorted(hidden or [])))))
    assert len(rows) == 1178 and all(r['min_blocks'] >= 0 for r in rows)
    with (args.out or root/'audit/three_blocks.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for years in (range(2021,2025), range(2025,2027)):
        for z in (1,2):
            subset = [r for r in rows if r['year'] in years and r['margin']==z]
            if subset:
                print(years,z,'N',len(subset),'one per solver',sum(r['one_per_side']==r['exact'] for r in subset),
                      'minimum blocks',sorted(Counter(r['min_blocks'] for r in subset).items()),
                      'distribution',sorted(Counter((r['A_blocks'], r['B_blocks']) for r in subset).items()))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions.')
    main()
