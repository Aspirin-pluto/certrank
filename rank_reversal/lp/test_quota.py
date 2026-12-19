"""Independent exact checks for the odd-r PAR-2 family. No third-party modules.
Run as python3 test_quota.py [odd r ...]. All wins are strict and all budgets
are continuous; sites include event values and left limits with tied solves.
"""
from fractions import Fraction as F
from itertools import combinations, product
from math import ceil
import sys

A, B = 0, 1
a, c, low, H = 3, 3, 4, 15
# Each run type is (solver, actual late solve time). Remaining records fail.
types = [(A, 11), (A, 14), (B, 10)]
times = sorted({a, low, H, *(t for _, t in types)})
# Flag False is a left limit. True is an ordinary event.
sites = [(x, at) for x in times for at in (False, True) if at or x > a]

def solved(t, site):
    x, at = site
    return t < x or (t == x and at)

def cost(t, site):
    return t if solved(t, site) else 2 * site[0]

def loss(winner, site):
    return tuple(cost(H, site)-cost(t, site) if s == winner
                 else cost(t, site)-cost(low, site) for s, t in types)

def dot(a, b):
    return sum(x*y for x, y in zip(a, b))

def det(u, v, w):
    return (u[0]*(v[1]*w[2]-v[2]*w[1]) - u[1]*(v[0]*w[2]-v[2]*w[0])
            + u[2]*(v[0]*w[1]-v[1]*w[0]))

def lp_vertices(caps, x, y, u, v):
    # Enumerate all vertices of the 3-variable hidden-mass LP, independently
    # of the integer tests. Identical records can be aggregated by type.
    constraints = [(x, u), (y, v)]
    for i in range(3):
        unit = tuple(int(i == j) for j in range(3))
        constraints += [(unit, caps[i]), (tuple(-a for a in unit), 0)]
    best = (-1, None)
    for three in combinations(constraints, 3):
        matrix, rhs = zip(*three)
        cols = list(zip(*matrix))
        d = det(*cols)
        if not d:
            continue
        z = tuple(F(det(*(cols[:i]+[rhs]+cols[i+1:])), d) for i in range(3))
        if all(dot(row, z) <= lim for row, lim in constraints):
            best = max(best, (sum(z), z))
    return best

def sums(seq, reverse=False):
    out = [0]
    for val in sorted(seq, reverse=reverse):
        out.append(out[-1] + val)
    return out

def count_and_overlap(caps, winner, p, q, x, y, u, v):
    # Groups in the same order as the manuscript. The status is always
    # taken at the first site, including the left-limit convention.
    groups = [[] for _ in range(4)]
    for (s, t), cap, a1, a2 in zip(types, caps, x, y):
        g = 2 * int(not solved(t, p)) + int(s != winner)
        groups[g].extend([(a1, a2)] * cap)
    expensive, rest = groups[0]+groups[3], groups[1]+groups[2]
    xe = sums(a for a, _ in expensive)
    xr = sums(a for a, _ in rest)
    yr = sums(b for _, b in rest)
    dp, dq = 2*p[0]-low, cost(H,q)-low
    hc = max(e+s for e in range(len(xe)) for s in range(len(xr))
             if xe[e]+xr[s] <= u and yr[s]+max(0, e*dp-u) <= v)
    # Compute the fixed-quota overlap test directly from the four lists.
    small = [sums(a for a, _ in g) for g in groups[:2]]
    large = [sums((a for a, _ in g), True) for g in groups[:2]]
    pa, pb = [sums(b for _, b in g) for g in groups[2:]]
    hi = -1
    for i, j, alpha, beta in product(*(range(len(g)+1) for g in groups)):
        lower = i*dp+j*dq+pa[alpha]+pb[beta]-v
        upper = u-beta*dp
        if max(lower, small[0][i]+small[1][j]) <= min(upper, large[0][i]+large[1][j]):
            hi = max(hi, i+j+alpha+beta)
    return hc, hi

def integer_opt(caps, x, y, u, v):
    # Exhaust all triples of integer type counts, no quota or count bound.
    best = (-1, None)
    xa, xb, xc = x
    ya, yb, yc = y
    for i in range(caps[0]+1):
        for j in range(caps[1]+1):
            rem1, rem2 = u-i*xa-j*xb, v-i*ya-j*yb
            for k in range(caps[2]+1):
                if k*xc <= rem1 and k*yc <= rem2:
                    best = max(best, (i+j+k, (i,j,k)))
    return best

def run(r):
    assert r > 0 and r % 2
    n = 15*r-1
    theta = n+1
    caps = (11*r, 3*r, 11*r)
    m = sum(caps)
    totals, lead = {}, {}
    for p in sites:
        for s in (A,B):
            solved_count = sum(k for (side,_), k in zip(types,caps) if side == s)
            totals[s,p] = (n-solved_count)*(2*p[0]) + sum(
                k*cost(t,p) for (side,t), k in zip(types,caps) if side == s)
        for s in (A,B):
            lead[s,p] = totals[1-s,p]-totals[s,p]
        # No public win in this family.
        assert all(lead[s,p] - dot(caps, loss(s,p)) < theta for s in (A,B))
    best_lp, best_integer, hc, hi, eligible = (-1,None),(-1,None),-1,-1,0
    for p, q in combinations(sites, 2):
        for winner in (A,B):
            u, v = lead[winner,p]-theta, lead[1-winner,q]-theta
            if min(u, v) < 0:
                continue
            eligible += 1
            x, y = loss(winner,p), loss(1-winner,q)
            rel = lp_vertices(caps, x, y, u, v)
            exact = integer_opt(caps, x, y, u, v)
            ct, ov = count_and_overlap(caps, winner, p, q, x, y, u, v)
            if r == 1:
                print(f'  r=1 sites {p}, {q}, allowances {u},{v}, hidden maxima'
                      f' count={ct}, LP={rel[0]}, I={ov}, integral={exact[0]}')
            best_lp, best_integer = max(best_lp, rel), max(best_integer, exact)
            hc, hi = max(hc, ct), max(hi, ov)
    assert eligible == 6
    b, kc, ki, star = ceil(m-best_lp[0]), m-hc, m-hi, m-best_integer[0]
    # Run Tails literally on both solvers. Use sorted indices to distinguish
    # copies of a time, then test each pass at all sites, in either order.
    def win(side, hidden):
        return any(lead[side,p]-dot(hidden,loss(side,p)) >= theta for p in sites)
    tails = []
    for side in (A,B):
        ids = sorted((idx for idx,(s,t) in enumerate(types) if s == side
                      for _ in range(caps[idx])), key=lambda idx:types[idx][1])
        def block(start, stop):
            return tuple(ids[start:stop].count(t) for t in range(3))
        d = next(i for i in range(len(ids)+1) if win(side,block(i,len(ids))))
        f = next(j for j in range(len(ids)-d+1) if win(1-side,block(d,len(ids)-j)))
        tails.append((m-len(ids)+d+f, d, f))
    kt = min(tails)[0]
    print(f'r={r:2}: k_c={kc:3}, b={b:3}, k_I={ki:3}, k*={star:3}, k_T={kt:3};'
          f' LP hide {best_lp[0]} at {tuple(str(z) for z in best_lp[1])};'
          f' integer hide {best_integer[0]} at {best_integer[1]};'
          f' Tails(cost,prefix,suffix)={tails}')
    assert best_lp[0] == 7*r
    assert best_lp[1] == (F(5*r,2), F(3*r), F(3*r,2))
    assert (kc,b,ki,star,kt) == (m-(139*r)//18, 18*r, 18*r+1, 18*r+1, m-(13*r)//2)

if __name__ == '__main__':
    for r in (list(map(int,sys.argv[1:])) or range(1,16,2)):
        run(r)
