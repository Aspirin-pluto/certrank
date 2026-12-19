"""Check the path and Tails hardness promise. Run python -B test_path_gap.py.

Only the original A has hidden solves, hence each split has at most one
nonempty early list. Enumerate its full path, including steps across ties.
All sites and losses are recomputed from PAR-2. No solver or data files.
"""
from collections import Counter
from itertools import combinations, combinations_with_replacement, product


def subset(values, target):
    sums = {0}
    for v in values:
        sums |= {s+v for s in sums}
    return target in sums


def path(early, quota, late):
    """Start at the prefix and move each pivot right by adjacent exchanges."""
    x, y = map(sum, zip(*(early[:quota] + late)))
    yield x, y
    for pivot in reversed(range(quota)):
        for j in range(pivot, len(early)-quota+pivot):
            x += early[j+1][0] - early[j][0]
            y += early[j+1][1] - early[j][1]
            yield x, y


def check(values, target):
    yes = subset(values, target)
    w = [2*v for v in values] + [1, 2*target+2]
    b = 2*target+1
    assert subset(w, b) == yes and b not in w and max(w) > b
    r, V = len(w), sum(w)
    n, K, M = 30*r-1, 6*r, 1000*r*(V+1)
    ell, H, P = 3*M, 6*M-25, M+76-V+b
    a, tau = ell-2, H-3
    ts = sorted([ell+P]*(8*r) + [ell+P+3*r*v for v in w] + [tau]*(3*r))
    A = [1]*(13*r) + [ell-41]*r + ts + [None]*(n-26*r)
    B = [a]*(27*r) + [None]*(n-27*r)
    assert len(A) == len(B) == n and len(ts) == 2*K

    # For each eligible site store the full-table allowance and the loss
    # per hidden record for that site's winner. Left limits precede events.
    sites = []
    for z in sorted({a, ell, H, *ts}):
        for left in (True, False):
            if left and z == a:
                continue
            def cost(t):
                return t if t is not None and t <= z-left else 2*z
            gap = sum(map(cost, B)) - sum(map(cost, A))
            if abs(gap) <= n:
                continue
            own = gap > 0
            loss = [cost(H)-cost(t) if own else cost(t)-cost(ell) for t in ts]
            sites.append(((z, left), own, abs(gap)-n-1, loss))

    # Tails with A fixed costs 2K. With B fixed try every prefix and suffix.
    prefix = next(d for d in range(2*K+1)
                  if any(own and sum(x[d:]) <= u for _, own, u, x in sites))
    hidden = max(h for h in range(2*K-prefix+1)
                 if any(not own and sum(x[prefix:prefix+h]) <= u
                        for _, own, u, x in sites))
    assert prefix == 3*r and 2*K-hidden == K+1

    # All choices of K hidden records, up to exchange of equal times.
    groups = Counter(ts)
    zero, *rest = sorted(groups)
    exact, overlap, hits = set(), set(), set()
    for (p, own, u, x), (q, other, v, y) in combinations(sites, 2):
        if own == other:
            continue
        # The first allowance alone rules out K+1 hidden units, even in
        # the unrestricted LP. Thus smaller disclosure costs are impossible.
        assert sum(sorted(x)[:K+1]) > u
        costs = dict(zip(ts, zip(x, y)))
        for counts in product(*(range(groups[t]+1) for t in rest)):
            fill = K-sum(counts)
            if not 0 <= fill <= groups[zero]:
                continue
            loss = [fill*costs[zero][j]+sum(c*costs[t][j] for c,t in zip(counts,rest))
                    for j in (0, 1)]
            if loss[0] <= u and loss[1] <= v:
                exact.add((p, q))

        z, left = p
        early = sorted((a1,a2) for t,a1,a2 in zip(ts,x,y) if t <= z-left)
        late = sorted(((a1,a2) for t,a1,a2 in zip(ts,x,y) if t > z-left),
                      key=lambda row: row[1])
        assert len({a1+a2 for a1,a2 in early}) <= 1
        assert len({a1 for a1,_ in late}) <= 1
        for h in (K, K-1):
            for i in range(max(0,h-len(late)), min(h,len(early))+1):
                walk = list(path(early, i, late[:h-i]))
                assert len(walk) == 1+i*(len(early)-i)
                if any(xx <= u and yy <= v for xx,yy in walk):
                    hits.add(h)
                # The endpoint segment tests the integral-quota relaxation.
                if h == K and walk[0][0] <= u and walk[-1][1] <= v and sum(walk[0]) <= u+v:
                    overlap.add((p,q,i))
    pair = ((tau, True), (H, False))
    assert exact == ({pair} if yes else set())
    assert overlap == {(*pair, K)} and hits == {K-1}
    return yes


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    totals = Counter()
    for size in range(1,4):
        for values in combinations_with_replacement(range(1,5), size):
            for target in range(1,sum(values)):
                try:
                    totals[check(values, target)] += 1
                except AssertionError as exc:
                    raise AssertionError((values, target)) from exc
    assert totals[True] and totals[False]
    print('PASS', totals[True], 'YES and', totals[False], 'NO instances,',
          'all site pairs, quotas, and adjacent exchanges')
