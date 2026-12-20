"""Verify the pre-horizon quota collapse and the endpoint Pareto construction.

Use 'python -B experiments/check_endpoint.py' from the study root.
The pre-horizon comparison enumerates every hidden subset of small logs.
The endpoint comparison scores all choices of the four multiplicities at
one fixed cell. Records of the same solver at the same time are exchangeable.
"""
from collections import Counter, defaultdict
from itertools import combinations, product

from check_fold import _frontier, _leads
from check_two import _examples, _score, _sites


def pre_horizon(cols, late, first, second, leads, ell, H):
    p, pl, gp, A = first
    q, ql, gq, B = second
    assert A != B and (q, ql) != (H, 0)
    dp, dq = 2*p-ell, 2*q-ell
    E = 0
    left, right, paid, middle = [], [], [], []
    for i, (s, index) in enumerate(late):
        t = cols[s][index]
        early, done = t <= p-pl, t <= q-ql
        if early == (s == A):
            E |= 1 << i
            if early:
                left.append(2*p-t)
            elif not done:
                left.append(dp)
            else:
                paid.append(2*q-t)
        elif early:
            right.append(t-ell)
        elif not done:
            right.append(0)
        else:
            middle.append(t-ell)
    paid.sort()
    middle.sort()
    truth = defaultdict(list)
    for mask, (u,v) in enumerate(zip(leads[first], leads[second])):
        e = (mask & E).bit_count()
        r = mask.bit_count()-e
        truth[e,r].append((u,v))

    for (e,r), all_pairs in truth.items():
        lam, k = max(0, e-len(left)), min(r, len(middle))
        fixed_x = lam*dp
        fixed_y = sum(paid[:lam]) + sum(middle[:k])
        total = fixed_x + fixed_y + (e-lam)*dp + (r-k)*dq
        reduced = set()
        for a,b in product(combinations(left, e-lam), combinations(right, r-k)):
            x = fixed_x + sum(a) + sum(b)
            reduced.add((gp-x, gq-(total-x)))
        # Every reduced pair is attainable and every Pareto vector survives.
        assert reduced <= set(all_pairs)
        assert reduced == set(_frontier(all_pairs)), (cols, first, second, e, r)
    return len(truth)


def check_small():
    # The three additional logs from check_fold are Horizon-only. Testing
    # them with both sites free also allows the second witness to precede H.
    extra = [(([6,6,24], [9,10,10]), 3, 12, 0, False),
             (([2,8,11,24], [8,9,9,10]), 3, 12, 4, False),
             (([6,6,24], [9,10,12]), 3, 12, 0, False)]
    counts = Counter()
    pairs = Counter()
    logs = 0
    for cols, ell, H, F, fixed in list(_examples()) + extra:
        sites = [s for s in _sites(cols, ell, H, fixed) if s[2] > F]
        eligible = [(p,q) for p,q in combinations(sites, 2)
                    if p[3] != q[3] and q[:2] != (H,0)]
        if not eligible:
            continue
        logs += 1
        late = [(s, i) for s, col in enumerate(cols) for i,t in enumerate(col)
                if ell <= t <= H]
        leads = {s:_leads(cols, late, s, ell, H) for s in sites}
        for p,q in eligible:
            kind = 'H-' if q[:2] == (H,1) else 'earlier'
            pairs[kind] += 1
            counts[kind] += pre_horizon(cols, late, p, q, leads, ell, H)
    assert counts['H-'] > 0 and counts['earlier'] > 0
    print('PASS pre-horizon:', logs, 'logs,', sum(pairs.values()), 'site pairs,',
          sum(counts.values()), 'frontiers including', counts['H-'], 'at H-')


def check_endpoint(d):
    ell, p = 2, (d+2)**2+2
    H = 2*p
    # Grouped solve times in order: early A, later A, failed A, early B,
    # later B. A failure costs twice the budget at either site.
    times = (d+4, H-1, 2*H, p, H-d-1)
    sizes = (3*d, 2*d, 4*d, d, 8*d)
    assert sum(sizes[:3]) == sum(sizes[3:]) == 9*d

    def advantage(z, omitted):
        # Positive means the intended winner is ahead. Each omitted solve
        # moves to its worst endpoint separately for each of the two wins.
        value = 0
        for i, (t,n,k) in enumerate(zip(times,sizes,omitted)):
            assert 0 <= k <= n
            winner = (i < 3) == (z == p)
            cost = (n-k)*_score(t,z,0) + k*_score(H if winner else ell,z,0)
            value += -cost if winner else cost
        return value

    gp, gq = (advantage(z,[0]*5) for z in (p,H))
    assert gp == d*(5*p-3*d-12) and gq == d*(2*H-p+11*d+18)
    x0, y0 = d*(2*p-d-4), d*(H+d-1)
    frontier = []
    totals = set()
    for lam,j in product(range(d+1), repeat=2):
        hidden = (d-lam, d-j, 0, j, lam)
        u,v = (advantage(z,hidden) for z in (p,H))
        x,y = gp-u, gq-v
        assert x == x0 + lam*(d+2) + j*(p-2)
        assert y == y0 - lam + j*(3-p)
        assert x+y-x0-y0 == (d+1)*lam+j
        totals.add(x+y)
        frontier.append((u,v))
    assert min(u for u,v in frontier) == d*(2*p-3*d-8) > 0
    assert min(v for u,v in frontier) == d*(p+10*d+19) > 0
    assert len(_frontier(frontier)) == len(totals) == (d+1)**2
    return len(totals)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions.')
    check_small()
    ds = list(range(1,17)) + [32,64,128]
    n = sum(map(check_endpoint, ds))
    print('PASS endpoint H:', len(ds), 'values of d,', n,
          'nondominated vectors, each with a distinct total within its cell')
