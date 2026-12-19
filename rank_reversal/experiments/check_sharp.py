"""One-tick boundary for fixed-count interval attainability under PAR-2.

Run with Python 3.10+ and assertions enabled. No project imports or solver
are needed. Optional arguments are integer values of r >= 2. Each r tests
both perturbations. Direct cost envelopes and exact integer exclusions work
for every size, including large multiplicities. Up to r=7 a second pass
enumerates every disclosure pattern modulo equal actual times, checking
the two extreme completion scores at all events and left limits.
"""
from itertools import product
from math import gcd
from sys import argv


def cheapest(losses, sizes, count):
    """Minimum sum of 'count' entries, with grouped multiplicities."""
    value = 0
    for loss, size in sorted(zip(losses, sizes)):
        take = min(count, size)
        value += take*loss
        count -= take
    assert count == 0
    return value


def check(r, sign):
    if r < 2 or sign not in (-1, 1):
        raise ValueError("Expected r >= 2 and sign in {-1,+1}.")
    n = 27*r
    K = 6*r
    M = 1000*r*(2*r+1)
    ell, H = 3*M, 6*M-25
    c, a, tau = ell-1, ell-2, H-3
    P = M+76-(2*r-1)
    t0 = ell+P
    # Zero, ordinary positive, exceptional positive, and terminal groups.
    times = (t0, t0+6*r, t0+6*r+sign, tau)
    sizes = (8*r, r-1, 1, 3*r)
    m = sum(sizes)
    last = max(times[:-1])
    # Balance the exceptional late solve by changing a known solve.
    # H+1 denotes failure. Every B run finishes at a.
    known_a = ((1,13*r),(c-40,r-1),(c-40-sign,1),(H+1,r))
    assert all(t<=c or t>H for t,_ in known_a)
    assert m == 12*r and sum(count for _,count in known_a)+m == n
    assert a < c < ell < min(times) <= last < tau < H
    # Costs are measured in units of 1/den ticks; the realised witness
    # tau - 1/den is strictly between the last variable time and tau.
    den = 2*n+1
    margin = n*den
    ordinary = (tau*den-1,False)
    pre = (tau*den,True)
    end = (H*den,False)
    events = sorted({a,c,ell,*times,H})
    sites = [(t*den,l) for t in events for l in (False,True) if t>a or not l]

    def data(key):
        h, left = key

        def cost(t):
            v = t*den
            return v if v<h or (v==h and not left) else 2*h

        base = n*cost(a)-sum(count*cost(t) for t,count in known_a)
        raw = tuple(cost(t) for t in times)
        actual = base-sum(b*w for b,w in zip(sizes,raw))
        x = tuple(cost(H)-w for w in raw)
        y = tuple(w-cost(ell) for w in raw)
        assert min(x+y)>=0
        return actual,x,y

    table = {key:data(key) for key in [*sites,ordinary]}

    def limits(key, hidden):
        actual,x,y = table[key]
        low = actual-sum(h*w for h,w in zip(hidden,x))
        high = actual+sum(h*w for h,w in zip(hidden,y))
        return low,high

    assert table[ordinary][0] < -margin and table[end][0] > margin
    # Localise the witnesses using sharp one-sided bounds for every set
    # of size at most K. These are obtained from the raw record costs.
    for key in sites:
        h,left = key
        actual,x,y = table[key]
        if key != end:
            assert actual-cheapest(x,sizes,m-K) <= margin
        if h <= last*den or (h >= tau*den and key!=pre):
            assert actual+cheapest(y,sizes,m-K) >= -margin
        # Even the first constraint rules out K-1 records at any site
        # earlier than H, whichever solver is named as the earlier winner.
        if key != end:
            assert actual+cheapest(y,sizes,m-K+1) >= -margin
    # On [last,tau) the upper score is affine and strictly decreasing
    # for every choice of hidden records. Maximise its change directly
    # by taking all positive contributions and omitting negative ones.
    start = (last*den,False)
    g0,_,y0 = table[start]
    g1,_,y1 = table[pre]
    assert g1-g0+sum(nj*max(0,b-a) for nj,a,b in zip(sizes,y0,y1)) < 0

    # Earlier win B at tau^-, later win A at H. The old count test
    # with no hidden terminal solve and K hidden variables passes.
    # Any K-set including a hidden terminal record exceeds the allowance.
    assert table[pre][0]%den==table[end][0]%den==0
    u = -table[pre][0]//den-(n+1)
    v = table[end][0]//den-(n+1)
    first = tuple(w//den for w in table[pre][2])
    second = tuple(w//den for w in table[end][1])
    assert all(x+y == H-ell for x,y in zip(first[:-1],second[:-1]))
    assert first[-1]+(K-1)*min(first) > u
    assert cheapest(first[:-1],sizes[:-1],K) <= u
    assert cheapest(second[:-1],sizes[:-1],K) <= v
    lo,hi = K*(H-ell)-v, u
    assert (lo,hi)==(K*P+1,K*P+6*r-1)
    distinct = sorted(set(first[:-1]))
    jumps = [b-a for a,b in zip(distinct,distinct[1:])]
    assert gcd(*jumps)==1 and len(jumps)==2
    delta = max(jumps)
    width = hi-lo
    assert width==delta-(2 if sign==1 else 1)
    # For sign +1 the all-zero sum is just below lo. Substitution of
    # even the cheapest positive weight already overshoots hi.
    # For sign -1 one exceptional record reaches hi exactly.
    assert K*min(first)==lo-1
    assert (K-1)*min(first)+distinct[1]==hi+(sign==1)
    hidden = (K-1,0,int(sign==-1),0)
    optimum = K+int(sign==1)
    assert m-sum(hidden)==optimum
    assert limits(end,hidden)[0] > margin
    assert limits(pre,hidden)[1] < -margin
    assert limits(ordinary,hidden)[1] < -margin

    patterns = 0
    if r<=7:
        free,fixed = m+1,m+1
        for choice in product(*(range(s+1) for s in sizes)):
            patterns += 1
            shown = m-sum(choice)
            all_limits = [limits(key,choice) for key in sites]
            if max(a for a,b in all_limits)>margin and min(b for a,b in all_limits)<-margin:
                free = min(free, shown)
            if limits(end,choice)[0]>margin and limits(ordinary,choice)[1]<-margin:
                fixed = min(fixed, shown)
        assert free == fixed == optimum
    return width,delta,K,optimum,patterns


if __name__=='__main__':
    if not __debug__:
        raise SystemExit("Enable Python assertions")
    cases = list(map(int,argv[1:])) or [2,3,4,5,6,7,10,100,10**6,10**20]
    total = 0
    print("r sign width max_jump count_bound optimum grouped_patterns")
    for r in cases:
        for sign in (+1,-1):
            values = check(r,sign)
            total += values[-1]
            print(r,sign,*values)
    print("PASS",2*len(cases),"tables,",total,"exhaustively checked grouped patterns")
