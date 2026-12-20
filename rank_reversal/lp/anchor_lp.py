"""Compute the rounded LP bound for horizon-anchored reversals.

Use python -B lp/anchor_lp.py. The tested value kI-1 changes feasibility at
most once per constant-kI interval, because demands increase with margin.
The LP uses the final winner at H and its opponent at a strictly earlier
site. All decisions use the loss vectors from the raw timing columns.
"""
import csv
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from bisect import bisect_right
import numpy as np
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'experiments'), str(ROOT/'par2')]
from profiles import cases, H, S
from check_witnesses import sweep, C
from boundaries import frontier


def data(name, fields):
    with (ROOT/'results'/(name+'.csv')).open(newline='') as stream:
        for row in csv.DictReader(stream):
            key = tuple(int(row[x]) for x in ('year','i','j'))
            yield key, tuple(int(row[x]) for x in fields.split())


def generate(cols, F, R):
    # Oriented columns are early winner and final winner, so G(H) < 0.
    gaps = sweep(*cols)
    B = -int(gaps[H, False])
    early = sorted((z,int(left),g) for (z,left),g in gaps.items()
                   if z-int(left)<H and g>F)
    assert B > F and min(max(g for _,_,g in early),B) == R
    z,left,A = np.asarray(early,dtype=np.int64).T
    assert np.all(z-left>C)
    s,t = np.asarray([(j,v) for j,col in enumerate(cols) for v in col
                      if C<v<=H],dtype=np.int64).T
    # X: first loss at p. Y: second loss at H, independent of p.
    price = np.where(t <= (z-left)[:,None],t,2*z[:,None])
    X = np.where(s==0,2*z[:,None]-price,price-(C+1))
    Y = np.where(s==0,t-(C+1),H-t)
    assert X.min() >= 0 and Y.min() >= 0
    return A,B,X,Y


def switches(cols,F,R,levels):
    A,B,X,Y = generate(cols,F,R)
    m = len(Y)
    first = A[:,None] - np.sort(X,axis=1).cumsum(axis=1)
    last = B - np.sort(Y).cumsum()
    @lru_cache(None)
    def envelope(i,j):
        return int(A[i:j].max()),X[i:j].min(axis=0)
    def result(k,lo,hi):
        h = m-k+1
        assert 1 <= h <= m
        best = lo
        if last[h-1] <= lo:
            return lo
        # The sum of the h smallest losses for each lead separately bounds
        # all fractional choices. Within a surviving range, use the largest
        # first lead and entrywise least first losses, then split by site.
        stack = [(0,len(A))]
        while stack and best<hi:
            i,j = stack.pop()
            if first[i:j,h-1].max() <= best:
                continue
            a,x = envelope(i,j)
            if a+B-int(np.partition(x+Y,h-1)[:h].sum()) <= 2*best+1:
                continue
            val = frontier(a,B,x,Y,h,best)
            if val <= best:
                continue
            if j == i+1:
                best = val
            else:
                g = (i+j)//2
                stack.extend([(i,g),(g,j)])
        return min(hi,best)
    vals = {k:result(k,lo,hi) for k,lo,hi in levels}
    envelope.cache_clear()
    return vals


def build():
    orientation = {key:(int(winner==key[2]),m,F,R) for key,(winner,m,F,R)
                   in data('anchored','winner m F R') if R>F}
    capacities = defaultdict(dict)
    for key,(m,h,I) in data('anchor_caps','m h overlap'):
        capacities[key][m-h] = I
    assert set(capacities) == set(orientation) and len(orientation)==108
    answer = {}
    with (ROOT/'lp/anchor_breaks.csv').open('w',newline='') as out:
        writer = csv.writer(out)
        writer.writerow('year i j low high kI split'.split())
        for key,_,cols in cases([2025,2026]):
            if key not in orientation:
                continue
            b,m,F,R = orientation[key]
            lo = F
            levels = []
            for k,hi in sorted(capacities[key].items()):
                assert lo <= hi
                if lo<hi:
                    levels.append((k,lo,hi))
                lo = hi
            assert lo == R
            oriented = cols[1-b],cols[b]
            cuts = switches(oriented,F,R,levels)
            for k,lo,hi in levels:
                assert lo <= cuts[k] <= hi
                writer.writerow((*key,lo,hi,k,cuts[k]))
                answer[key,k] = lo,hi,cuts[k]
    assert {k for k,_ in answer} == set(orientation)
    return answer

if __name__=='__main__':
    print('LP intervals',len(build()))
