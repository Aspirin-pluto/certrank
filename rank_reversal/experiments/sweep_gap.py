"""Grouped exhaustive checks for the unbounded additive prefix loss.

The solver tables have three groups of late successes and known failures.
A candidate disclosure is represented exactly by its group multiplicities.
For a given winning direction, an ordered gain prefix can be included in a
list if one can show all higher-gain groups before using any lower gain.
Gain ties allow arbitrary order. Consequently the best permitted prefix
uses the disclosed members of the first incompletely disclosed gain level,
then stops. All remaining disclosed records are available for the other win.

For this release the gain ordering on each half-open event interval persists
at its limiting right boundary. Thus checking actual events and left limits
exhausts the continuous window for either prefix direction. A strict winner
at a left limit can be moved inward to an ordinary budget.
"""
import sys
from itertools import product


def check(r):
    assert r>=1
    n, a, low, H = 18*r, 3, 4, 15
    groups = (9*r, 3*r, 9*r)
    den = 2*n+1

    def row(h, left=False):
        # Costs in units of 1/(2n+1) clock ticks.
        def score(t):
            return t*den if t*den<h or (t*den==h and not left) else 2*h
        b = 9*r*score(10) + 9*r*score(H+1)
        a = 9*r*score(11) + 3*r*score(14) + 6*r*score(H+1)
        xa = score(H)-score(11), score(H)-score(14), score(10)-score(low)
        xb = score(11)-score(low), score(14)-score(low), score(H)-score(10)
        return (b-a-n*den,xa),(a-b-n*den,xb)

    def prepare(margin,gains):
        # Remove the full credit of every record to obtain the public margin.
        base = margin-sum(v*c for v,c in zip(gains,groups))
        levels = [tuple(i for i,x in enumerate(gains) if x==v)
                  for v in sorted(set(gains),reverse=True) if v]
        return base,gains,levels

    sites = [row(a*den)]
    for h in (low,10,11,14,H):
        sites += [row(h*den,True),row(h*den)]
    eligible = [[prepare(*s[w]) for s in sites if s[w][0]>0] for w in (0,1)]

    def wins(shown,elig):
        full, prefix = False, False
        for base,gains,levels in elig:
            if base+sum(s*v for s,v in zip(shown,gains))<=0:
                continue
            full = True
            margin = base
            for level in levels:
                margin += sum(shown[i]*gains[i] for i in level)
                if any(shown[i]<groups[i] for i in level):
                    break
            if margin>0:
                prefix = True
                break
        return full,prefix

    free=ordered=sum(groups)+1
    for shown in product(*(range(g+1) for g in groups)):
        total=sum(shown)
        if total>=ordered:
            continue
        first,pa=wins(shown,eligible[0])
        if first:
            second,pb=wins(shown,eligible[1])
            if second:
                free=min(free,total)
                if pa or pb:
                    ordered=min(ordered,total)

    h1 = prepare(*row(H*den)[0])
    q2 = prepare(*row(11*den-1)[1])
    s = (9*r,0,6*r+1)
    assert wins(s,[h1])[0] and wins(s,[q2])[0]
    s = (7*r+1,0,9*r)
    assert wins(s,[h1])[1] and wins(s,[q2])[0]
    assert (free,ordered)==(15*r+1,16*r+1)
    return free,ordered


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    for r in map(int,sys.argv[1:] or range(1,9)):
        print('r',r,'Free, unrestricted prefix',*check(r))
