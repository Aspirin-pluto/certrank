"""Exact, grouped checks for the symmetric single-checkpoint construction.

All totals come directly from the two extreme PAR-2 completions. In each
half-open interval between consecutive events the gaps are affine and the
order of the gains (including ties) is fixed. For a first prefix winning
at an interior budget, that same prefix wins at the event or the strict
left limit. Trim it to the first winning item there. The trimmed prefix
extends at no greater cost. Conversely, a prefix winning at a left limit
wins just inside the interval, where it may again be trimmed. Thus these
sites suffice even for Sweep, which can choose any first budget and any
order among equal gains. No optimiser or floating point arithmetic is used.
"""
from itertools import product
import sys


def check(k):
    if k < 7:
        raise ValueError("k must be at least 7")
    n, c, ell, H = 8*k-2, 4, 5, 10*k**3
    x, z, y = 7, 7*k, H-4*k*k
    sizes = k, k-2, k
    assert sum(sizes)+4*k-2+(k+2) == n
    assert c < ell < x < z-1 < z < y-1 < y < H
    sites = [(c,False)] + [(t,left) for t in (ell,x,z,y,H) for left in (True,False)]
    sites += [(z-1,False),(y-1,False)]

    def costs(h,left):
        def par(t):
            return t if t<h or (t==h and not left) else 2*h
        b = (6*k-3)*par(c)+(2*k+1)*par(H+1)
        known_a = (4*k-2)*par(2)+(k+2)*par(H+1)
        return b-known_a, par(x),par(z),par(y),par(ell),par(H)

    def shortest_prefix(S, gains, lead):
        # Some ordering by nonincreasing gain has S as its shortest
        # winning prefix iff all chosen gains dominate all omitted gains
        # and removing a least-gain chosen record forfeits the win.
        if lead <= n:
            return False
        if not any(S):
            return True
        last = min(g for g,t in zip(gains,S) if t)
        if lead-last > n:
            return False
        return all(g<=last or t==cap for g,t,cap in zip(gains,S,sizes))

    raw = [costs(*site) for site in sites]
    pos,neg,prefixes = set(),set(),set()
    for i,j,l in product(*(range(s+1) for s in sizes)):
        S = i,j,l
        hidden = sum(sizes)-sum(S)
        for site,(base,cx,cz,cy,lo,hi) in zip(sites,raw):
            gap = base-i*cx-j*cz-l*cy
            a_lead,b_lead = gap-hidden*hi, hidden*lo-gap
            if a_lead>n:
                pos.add(S)
            if b_lead>n:
                neg.add(S)
            # Prefixes longer than the explicit upper bound cannot improve it.
            if sum(S)<=k+3:
                is_a = shortest_prefix(S,(hi-cx,hi-cz,hi-cy),a_lead)
                is_b = shortest_prefix(S,(cx-lo,cz-lo,cy-lo),b_lead)
                if is_a or is_b:
                    prefixes.add(S)
                if S==(0,k-2,3) and site==(z-1,False):
                    assert is_b
            if S==(2,k-2,2):
                if site==(H,False):
                    assert a_lead>n
                if site==(z-1,False):
                    assert b_lead>n
            if S==(0,0,k) and site==(y-1,False):
                assert b_lead>n

    both = pos & neg

    def shortest(pool):
        d = min(map(sum,pool))
        return {S for S in pool if sum(S)==d}

    # Check all shortest one-sided lists, including non-prefix lists.
    # Within a group all records are interchangeable.
    P,Q = shortest(pos),shortest(neg)
    assert P=={(k,0,0)} and Q=={(0,0,k)}
    assert shortest(both)=={(2,k-2,2)}

    def extend(S):
        return min(sum(T) for T in both if all(a<=b for a,b in zip(S,T)))

    reuse = {extend(S) for S in P|Q}
    assert reuse=={2*k}
    # A union of an initial and a final segment of realised times
    # either skips Z or includes all of at least one outer group.
    tails = min(i+j+l for i,j,l in both if j==0 or i==k or l==k)
    assert tails==2*k
    assert (0,k-2,3) in prefixes and (2,k-2,3) in both
    sweep = min(extend(S) for S in prefixes)
    assert sweep==k+3
    return min(map(sum,both)),min(reuse),tails,sweep


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit("Enable Python assertions")
    cases=list(map(int,sys.argv[1:])) or [*range(7,21),24,32,40]
    print("k Free Reuse Tails Sweep")
    for k in cases:
        print(k,*check(k))
