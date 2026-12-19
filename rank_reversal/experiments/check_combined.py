"""Exact checks for the eight-instance separation from both count and LP.

Adapted from check_half.py. Only Python 3 and its standard library are needed.
H+1 encodes infinity. The first coordinate is always A's lead, even if B
wins first. All event values, left limits and hidden sets are enumerated.
For integral quotas (or just integral total mass), fractional lead vectors
form the convex hull of corresponding integral lead vectors. The maximum of
the smaller lead occurs at a vertex or where a segment meets the diagonal.
Thresholds are floored only after this optimisation and clipped below at F.
"""
from fractions import Fraction
from itertools import combinations


def hull_threshold(points):
    best = max(min(x, y) for x, y in points)
    for x, y in points:
        if x > y:
            for u, v in points:
                if u < v:
                    best = max(best, (x * v - y * u) // (x - y + v - u))
    return best


def check(d):
    assert d >= 2
    a = c = 4*d - 1
    lo = c + 1
    H = 19*d + 252*d*d
    A = [1]*4 + [19*d]*3 + [H+1]
    B = [3*d+1]*4 + [4*d, 19*d, 20*d, H]
    runs = [(s,t) for s,row in enumerate((A,B)) for t in row if lo <= t <= H]
    assert len(A) == len(B) == 8 and len(runs) == 7 and max(A[:4]+B[:4]) <= c
    sites = {}
    for z in sorted({a,lo,H,*(t for t in A+B if a <= t <= H)}):
        for off in ((-1,0) if z > a else (0,)):
            def cost(t):
                return t if t <= z + off else 2*z
            g = sum(map(cost,B)) - sum(map(cost,A))
            x = [cost(H)-cost(t) if s==0 else cost(t)-cost(lo) for s,t in runs]
            y = [cost(H)-cost(t) if s==1 else cost(t)-cost(lo) for s,t in runs]
            sites[z,off] = g,x,y
    F = max(max(g-sum(x), -g-sum(y)) for g,x,y in sites.values())
    R = min(max(g for g,_,_ in sites.values()), max(-g for g,_,_ in sites.values()))
    assert (F,R) == (12*d,18*d)

    # C, L, I and Z are the count, ordinary LP, integral-quota and exact thresholds.
    m = len(runs)
    C,L,I,Z = ([F]*(m+1) for _ in range(4))
    orders = set()
    for p,(g,x,_) in sites.items():
        if g <= F:
            continue
        for q,(neg,_,y) in sites.items():
            if -neg <= F:
                continue
            orders.add(p < q)
            first = min(p,q)
            group = [(s,t<=sum(first)) for s,t in runs]
            for h in range(m+1):
                all_points, by_quota = set(), {}
                for hidden in combinations(range(m), h):
                    point = g-sum(x[i] for i in hidden), -neg-sum(y[i] for i in hidden)
                    Z[h] = max(Z[h],min(point))
                    all_points.add(point)
                    tag = tuple(sorted(group[i] for i in hidden))
                    by_quota.setdefault(tag,set()).add(point)
                L[h] = max(L[h],hull_threshold(all_points))
                I[h] = max(I[h],max(map(hull_threshold,by_quota.values())))

            # Evaluate both count inequalities in chronological order.
            u,v,X,Y,s0 = (g,-neg,x,y,0) if p < q else (-neg,g,y,x,1)
            E = [i for i,(s,done) in enumerate(group) if (s==s0)==done]
            T = [i for i in range(m) if i not in E]
            D = 2*first[0]-lo
            for e in range(len(E)+1):
                xe = sum(sorted(X[i] for i in E)[:e])
                for r in range(len(T)+1):
                    xr = sum(sorted(X[i] for i in T)[:r])
                    yr = sum(sorted(Y[i] for i in T)[:r])
                    score = min(u-xe-xr, v-yr, (u+v-yr-e*D)//2)
                    C[e+r] = max(C[e+r],score)

    assert orders == {True,False}
    assert I == Z == [R]+[F]*m
    assert C[1] == R and L[1] == R-1
    assert all(C[h+1] <= C[h] and L[h+1] <= L[h] for h in range(m))

    g,x,_ = sites[20*d,-1]
    neg,_,y = sites[H,0]
    i,j = runs.index((0,19*d)),runs.index((1,4*d))
    alpha = Fraction(1,21*d)
    assert (g-alpha*x[i]-(1-alpha)*x[j], -neg-alpha*y[i]-(1-alpha)*y[j]) == (R-1,R)
    assert Fraction(min(C[1],L[1])-F,R-F) == 1-Fraction(1,6*d)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    for d in range(2,102):
        check(d)
    print('PASS d = 2,...,101, all event pairs and all 128 hidden sets')
    print('F = 12d, R = C[1] = 18d, L[1] = R-1, I[h] = Z[h] = F for h >= 1')
    print('The stronger of counting and LP misses on fraction 1 - 1/(6d).')
