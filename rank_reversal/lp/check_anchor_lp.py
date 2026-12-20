"""Independent check of fixed-horizon LP thresholds on small timing tables.

At integer hidden mass h the box intersected by sum(x)=h is the convex
hull of its h-subset indicators. At one earlier site, project every such
indicator to the two adverse leads, then test every point and every chord
crossing the diagonal. This recovers the fractional optimum before rounding
without invoking a sorting oracle, a vertex solver, or any quota tests.
"""
from itertools import combinations
from random import Random

from anchor_lp import C, H, S, switches
from check_witnesses import START


def best_chord(points):
    best = max(min(x,y) for x,y in points)
    for x,y in points:
        if x <= y:
            continue
        for v,w in points:
            if v < w:
                # Parameter t on the segment from (x,y) to (v,w)
                # where both leads coincide is (x-y)/(x-y+w-v).
                best = max(best,(x*w-y*v)//(x-y+w-v))
    return best


def exhaustive(cols):
    times = sorted({START,C+1,H}.union(t for col in cols for t in col if START<=t<=H))
    sites = [(z, left) for z in times for left in (1,0) if START<=z-left<H]
    late = [(s,k) for s,col in enumerate(cols) for k,t in enumerate(col) if C<t<=H]
    m = len(late)

    def gap(hidden,winner,z,left):
        def price(s):
            bound = H if s==winner else C+1
            vals = [bound if (s,k) in hidden else t for k,t in enumerate(cols[s])]
            return sum(t if t<=z-left else 2*z for t in vals)
        return price(1-winner)-price(winner)

    F = max(0,gap(late,1,H,0),max(gap(late,0,z,left) for z,left in sites))
    R = min(gap([],1,H,0),max(gap([],0,z,left) for z,left in sites))
    if R<=F:
        return None
    correct = {}
    for h in range(1,m+1):
        thresholds = []
        for z,left in sites:
            points = {(gap(mask,0,z,left),gap(mask,1,H,0)) for mask in combinations(late,h)}
            thresholds.append(best_chord(points))
        correct[m-h+1] = max([F]+thresholds)
    return F,R,correct


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    rng = Random(407)
    times = [x*S for x in (1,30,45,60,61,100,200,1600,2500,4999,5000,10000)]
    domains = checks = interior = 0
    for _ in range(800):
        a,b = (rng.choices(times,k=4) for _ in range(2))
        if sum(a)==sum(b):
            continue
        cols = (a,b) if sum(a)>sum(b) else (b,a)
        truth = exhaustive(cols)
        if truth is None:
            continue
        F,R,correct = truth
        result = switches(cols,F,R,[(k,F,R) for k in sorted(correct)])
        assert result==correct, (cols,result,correct)
        domains += 1
        checks += len(result)
        interior += sum(F<x<R for x in result.values())
    assert min(domains,checks,interior)>0
    print('PASS fixed-horizon LP on 800 small tables,',domains,'joint domains,',
          checks,'mass levels,',interior,'interior thresholds')


if __name__=='__main__':
    main()
