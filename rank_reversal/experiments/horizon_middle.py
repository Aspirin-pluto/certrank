"""Which Horizon optima follow from the middle solves of Theorem 5?

Use full logs to evaluate the structural test. Exact optima only score the
test afterwards. All bounds are in total microseconds with open upper ends.
Run from the study root. Pass --csv results/horizon_middle.csv to export.
"""
import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np
from profiles import load, ROOT, S, H

ELL = 60*S + 1
ONE = 400*S


def read(name):
    with (ROOT/'results'/(name+'.csv')).open(newline='') as f:
        for row in csv.DictReader(f):
            yield {col: int(v) for col,v in row.items()}


def key(r):
    return (r['year'],r['i'],r['j'])


def middle(a, b, m, floor):
    # A wins early, B at H. Include H- but exclude the event H.
    knots = np.unique(np.r_[30*S, ELL, H, a, b])
    knots = knots[(knots >= 30*S) & (knots <= H)]
    clock = np.r_[knots[:-1], knots[1:]]
    cutoff = np.r_[knots[:-1], knots[1:]-1]

    def score(t):
        t = np.sort(t)
        rank = np.searchsorted(t,cutoff,side='right')
        return np.r_[0,t.cumsum()][rank] + 2*clock*(len(t)-rank)

    early = score(b)-score(a)
    final = int(a.sum()-b.sum())
    assert min(max(early),final)>floor
    times = np.sort(a[(a >= ELL) & (a <= H)])
    prefix = np.r_[0,(times-ELL).cumsum()]
    caps = np.full(m+1,floor,dtype=np.int64)
    for p,cut,g in zip(clock,cutoff,early):
        if g <= floor:
            continue
        assert cut >= ELL
        # At p- a tie at p still counts as unfinished. Apply the cutoff
        # in Theorem 5 using the limiting price p, not the last tick p-1.
        lo = times.searchsorted(cut,side='right')
        hi = max(lo,times.searchsorted(H-p+ELL,side='right'))
        limit = np.minimum(g,final-(prefix[lo:hi+1]-prefix[lo]))
        caps[:len(limit)] = np.maximum(caps[:len(limit)],limit)
    assert caps[0] == min(max(early),final) and np.all(caps[:-1]>=caps[1:])
    return caps


def width(feasible, bound, floor):
    # At h, a list works below feasible[h]. The bound excludes h+1
    # omissions from bound[h+1] onwards. The intersections are disjoint.
    assert np.all(feasible <= bound)
    return int(np.maximum(0,feasible-np.r_[bound[1:],floor]).sum())


def analyse():
    raw = {year:load(year)[2] for year in (2025,2026)}
    cohorts = {key(r):r for r in read('anchored') if r['F'] < r['R']}
    caps = defaultdict(list)
    for r in read('anchor_caps'):
        caps[key(r)].append(r)
    assert len(cohorts)==108 and cohorts.keys()==caps.keys()
    rows = []
    for k,r in sorted(cohorts.items()):
        y,i,j = k
        a,b = raw[y][:,[i,j]].T
        if a.sum() < b.sum():
            a,b = b,a
        m,F,R = r['m'],r['F'],r['R']
        assert a.size==b.size==400 and a.sum()>b.sum()
        assert sum(int(((v>=ELL)&(v<=H)).sum()) for v in (a,b)) == m
        M = middle(a,b,m,F)

        def curve(name):
            v = np.full(m+1,F,dtype=np.int64)
            for h,d in enumerate(caps[k]):
                assert (d['F'],d['R'],d['m'],d['h'])==(F,R,m,h)
                v[h] = d[name]
            assert v[0]==R and np.all(v[:-1]>=v[1:])
            return v

        T,C,I = map(curve,('tails','count','overlap'))
        assert np.all(M<=T) and np.all(T<=I) and np.all(I<=C)
        stage = 'outside'
        if F <= ONE < R:
            def cost(arr):
                return m-int(np.flatnonzero(arr>ONE)[-1])
            mc,tc,cc,ic = map(cost,(M,T,C,I))
            assert (tc,cc,ic)==(r['tails'],r['count'],r['overlap'])
            stage = ('middle' if mc==cc else 'count' if tc==cc else
                     'quota' if tc==ic else 'unresolved')
        # The labels above never consult the exact threshold. Compare now.
        Z = curve('exact')
        assert np.all(T<=Z) and np.all(Z<=I)
        if stage!='outside':
            assert cost(Z)==r['exact']
            assert (stage=='unresolved')==(r['tails']>r['exact'])
        measures=[width(U,V,F) for U,V in [(M,C),(T,C),(T,I),(T,Z)]]
        assert measures==sorted(measures) and measures[-1] <= R-F
        rows.append(dict(year=y,i=i,j=j,domain=R-F,middle_count=measures[0],
                         tails_count=measures[1],tails_quota=measures[2],
                         tails_optimal=measures[3],stage_1s=stage))
    return rows


def main():
    if not __debug__:
        raise SystemExit('Enable assertions.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path)
    args = parser.parse_args()
    rows = analyse()
    assert Counter(r['stage_1s'] for r in rows)==dict(middle=45,count=4,quota=3,unresolved=8,outside=48)
    for y in (2025,2026,None):
        group = [r for r in rows if y is None or y==r['year']]
        print(y or 'Pooled',len(group),'domains, 1 s:',dict(Counter(r['stage_1s'] for r in group)))
        for label in ['middle_count','tails_count','tails_quota','tails_optimal']:
            avg = sum(Fraction(r[label],r['domain']) for r in group)/len(group)
            print(' ',label,format(float(100*avg),'.8f'),'%')
        first = [r for r in group if r['stage_1s']=='middle']
        print('  Tails fails elsewhere among middle hits:',
              sum(r['tails_optimal']<r['domain'] for r in first),'of',len(first))
    if args.csv:
        with args.csv.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    print('PASS paired Horizon middle, count and quota coverage on all 108 domains')


if __name__ == '__main__':
    main()
