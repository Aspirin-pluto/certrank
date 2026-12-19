"""Regression for the Tails separation on the one-checkpoint hardness family.

Run python -B test_tails_gap.py. Standard library only. All arithmetic is
integral. No optimiser, precomputed results or implementation of Tails
is imported. A failed assertion reports the source instance.
"""

from collections import Counter
from itertools import combinations_with_replacement, product
from math import comb


def instance(weights, b):
    r, V = len(weights), sum(weights)
    assert 0 < b < V and min(weights) >= 1
    n, M = 30*r-1, 1000*r*(V+1)
    ell, H = 3*M, 6*M-25
    a, c = ell-2, ell-1
    P = M+76-V+b
    late = sorted([ell+P+3*r*w for w in weights] +
                  [ell+P]*(8*r) + [H-3]*(3*r))
    # None represents a known failure at H.
    A = [1]*(13*r) + [c-40]*r + late + [None]*(n-26*r)
    B = [a]*(27*r) + [None]*(n-27*r)
    assert len(A) == len(B) == n and c < min(late) <= max(late) < H
    return a, c, H, A, B


def check(weights, b):
    a, c, H, A, B = instance(weights, b)
    r, n = len(weights), len(A)
    K, den = 6*r, 2*n+1
    tau = H-3
    events = {a, c+1, H} | {t for t in A+B if t is not None and a <= t <= H}
    # Actual events, one-sided limits, and an ordinary rational witness.
    sites = [(t*den, left) for t in sorted(events)
             for left in (True, False) if not left or t > a]
    before = len(sites)
    sites.append((tau*den-1, False))
    jump, end = sites.index((tau*den, True)), sites.index((H*den, False))

    def cost(t, tick, left):
        # Times and budget are compared after multiplying by 2n+1.
        if t is None or t*den > tick or (t*den == tick and left):
            return 2*tick
        return t*den

    charges = {t: tuple(cost(t, *site) for site in sites)
               for t in set(A+B+[c+1, H])}

    def scores(col):
        return tuple(map(sum, zip(*(charges[t] for t in col))))

    def late(col):
        return sorted(t for t in col if t is not None and c < t <= H)

    def leads(x, y, hidden, own):
        # Only x's late solves can be hidden. The other column is fixed.
        # Evaluate raw PAR-2 on the completion adverse to the intended win.
        replacement = H if own else c+1
        unknown = Counter(hidden)
        actual = Counter(x)
        assert not (unknown-actual)
        adverse = list((actual-unknown).elements()) + [replacement]*len(hidden)
        left, right = (adverse, y) if own else (y, adverse)
        return tuple(v-u for u, v in zip(scores(left), scores(right)))

    def two_pass(x, y):
        ts = late(x)
        # Explicitly try every prefix length. With the prefix fixed, try
        # each possible length of the adjacent hidden block.
        pref = [max(leads(x, y, ts[j:], True)) > n*den
                for j in range(len(ts)+1)]
        assert pref == sorted(pref)
        start = pref.index(True)
        good = [max(leads(x, y, ts[start:start+h], False)) > n*den
                for h in range(len(ts)-start+1)]
        assert good == sorted(good, reverse=True)
        h = sum(good)-1
        assert h >= 0
        return start, h, len(ts)+len(late(y))-h

    orientations = [two_pass(A, B), two_pass(B, A)]
    start, hidden_n, size = orientations[0]
    assert orientations[1] == (0, 0, 12*r)
    assert start == 3*r + (sum(weights)-b < 3)
    assert hidden_n == K-1 and min(row[2] for row in orientations) == K+1
    assert size == K+1
    ts = late(A)
    block = ts[start:start+hidden_n]
    assert tau not in block
    assert leads(A, B, block, True)[end] > n*den
    worst = leads(A, B, block, False)
    assert min(worst[jump], worst[before]) > n*den
    assert max(leads(A, B, ts[start:start+K], False)) <= n*den

    # Independently determine the exact optimum. Equal times are exchangeable.
    # Evaluate every grouped list of size K-1 and K at all sites. Monotonicity
    # excludes all smaller lists if no list of size K-1 works.
    full = [v-u for u, v in zip(scores(A), scores(B))]
    groups = Counter(ts)
    zero, *others = sorted(groups)
    vectors = []
    for fill in (H, c+1):
        vectors.append({t: tuple(u-v for u, v in zip(charges[t], charges[fill]))
                        for t in groups})
    choose = {t: [comb(k, h) for h in range(k+1)] for t, k in groups.items()}
    patterns, represented, feasible = 0, Counter(), set()
    # A single column of hidden times suffices since B is public.
    pos = [i for i, v in enumerate(full) if v > n*den]
    neg = [i for i, v in enumerate(full) if v < -n*den]
    for nums in product(*(range(groups[t]+1) for t in others)):
        rest = tuple((t, k) for t, k in zip(others, nums) if k)
        multiplicity = 1
        for t, k in rest:
            multiplicity *= choose[t][k]
        for shown in (K-1, K):
            h = len(ts)-shown-sum(nums)
            if not 0 <= h <= groups[zero]:
                continue
            counts = rest + ((zero, h),)
            represented[shown] += multiplicity*choose[zero][h]
            patterns += 1
            wins_a = any(full[i] + sum(k*vectors[0][t][i] for t, k in counts)
                         > n*den for i in pos)
            wins_b = any(full[i] + sum(k*vectors[1][t][i] for t, k in counts)
                         < -n*den for i in neg)
            if wins_a and wins_b:
                feasible.add(shown)
    for shown in (K-1, K):
        assert represented[shown] == comb(12*r, shown)
    subset = any(sum(t for t, take in zip(weights, mask) if take) == b
                 for mask in product((0, 1), repeat=r))
    assert feasible == ({K} if subset else set())
    return subset, start-3*r, patterns


def cases():
    # Exhaustive up to permutation, including repetitions and gaps.
    for r in range(1, 5):
        for weights in combinations_with_replacement(range(1, 7), r):
            for b in range(1, sum(weights)):
                yield weights, b
    # Larger r, repeated weights, and input integers beyond machine precision.
    for weights in ((1, 2, 4, 8, 16), (3,)*7, (1, 2**65, 2**130),
                    (10**35, 10**37, 10**40, 10**42)):
        V = sum(weights)
        for b in sorted({1, weights[0], V//2, V-3, V-2, V-1}):
            yield weights, b


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    stats, total = Counter(), 0
    for weights, b in cases():
        try:
            yes, offset, patterns = check(weights, b)
        except AssertionError as err:
            raise AssertionError((weights, b)) from err
        stats[yes, offset] += 1
        total += patterns
    assert len(stats) == 4
    print('PASS Tails separation:', sum(stats.values()), 'instances,', total,
          'grouped patterns at K-1 and K, both Tails orientations')
    for flag in (True, False):
        print('YES' if flag else 'NO', 'prefix 3r:', stats[flag, 0],
              'prefix 3r+1:', stats[flag, 1])


if __name__ == '__main__':
    main()
