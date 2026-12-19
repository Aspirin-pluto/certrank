"""Verify the Satsuma inset with integer inequalities on raw 2026 times.

From the supplement root run python -B verify_inset.py. The only input data
are data/raw/sc2026/scores.csv. This script uses the site and loss definitions
of experiments/check_satsuma.py but no saved profiles, costs or witnesses.
Here eta denotes the strict total margin, in microseconds, and h counts the
times left free. A site (t, True) denotes the left limit at t.
"""
from itertools import accumulate, combinations, product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent/'experiments'))
from check_satsuma import gap, late, losses, options, times

P = (3519110000, True)
Q = (80740000, True)
LOW, HIGH = 490650048, 491245024
X, Y = losses(P, 0), losses(Q, 1)


def replay(free, eta):
    # Verify feasibility at P and Q, the two witnesses for the inset.
    assert len(set(free)) == len(free) and set(free) <= late
    assert gap[P] - sum(X[j] for j in free) > eta
    assert -gap[Q] - sum(Y[j] for j in free) > eta


def tails(pos, neg):
    # Scan the sorted prefix followed by the shortest suffix, both orders.
    best = 0
    for side in (0, 1):
        order = sorted((j for j in late if j%2 == side), key=lambda j: (times[j],j))
        own, other = (pos,neg) if side == 0 else (neg,pos)
        start = len(order)
        for _, allowance, x in own:
            for i, value in enumerate(accumulate((x[j] for j in reversed(order)), initial=0)):
                if value > allowance:
                    break
                start = min(start, len(order)-i)
        for _, allowance, y in other:
            for n, value in enumerate(accumulate((y[j] for j in order[start:]), initial=0)):
                if value > allowance:
                    break
                best = max(best,n)
    return len(late)-best


def candidates(pos, neg, h):
    # The bound holds even for a fractional hidden set in [0,1]^m of mass h.
    # Its weighted loss is at least the sum of the h cheapest weighted losses.
    for p,u,x in pos:
        for q,v,y in neg:
            for w in (1,2,3):
                if sum(sorted(x[j]+w*y[j] for j in late)[:h]) > u+w*v:
                    break
            else:
                yield p,q


def integral_deficit(eta):
    # For h=48 only P,Q survive at and above LOW inside the inset.
    # Filter indivisible items, enumerate positive-Y subsets and minimise
    # X on the remaining slots by taking the cheapest zero-Y items.
    u, v = gap[P]-eta-1, -gap[Q]-eta-1
    allowed = [j for j in late if X[j] <= u and Y[j] <= v]
    zero = sorted(j for j in allowed if Y[j] == 0)
    prefix = list(accumulate(sorted(X[j] for j in zero), initial=0))
    positive = [j for j in allowed if Y[j] > 0]
    assert len(positive) == 53 and len(zero) >= 48
    assert sum(sorted(Y[j] for j in positive)[:4]) > v
    return min(sum(X[j] for j in subset) + prefix[48-r] - u
               for r in range(4) for subset in combinations(positive,r)
               if sum(Y[j] for j in subset) <= v)


def inset():
    # At LOW-1 an integer set of size 48 exists. Removing one element
    # gives an integer set of size 47 that still fits through HIGH.
    zero = sorted((j for j in late if Y[j] == 0), key=X.get)[:45]
    a, b = zero+[87,265,27], zero+[87,123,27]
    assert len(a) == len(b) == 48
    replay(a, LOW-1)
    replay(zero[:-1]+[87,265,27], HIGH)
    pos,neg = options(LOW)
    # Increasing eta can only remove pairs or decrease their allowances.
    # A pair eliminated here stays eliminated up to and including HIGH.
    assert list(candidates(pos,neg,48)) == [(P,Q)]
    assert integral_deficit(LOW) == 1  # One tick too much X even at LOW.

    # A convex combination of a and b has integer quotas. Show it fits
    # through HIGH-1 by balancing the two guaranteed leads exactly.
    def group(j):
        return j%2, times[j] <= Q[0]-Q[1]

    assert group(265) == group(123)
    u = gap[P]-HIGH
    v = -gap[Q]-HIGH
    xa, xb = (sum(X[j] for j in choice) for choice in (a,b))
    ya, yb = (sum(Y[j] for j in choice) for choice in (a,b))
    assert xb < u < xa and ya < v < yb and xa+ya == xb+yb == u+v
    # At HIGH even the relaxation fails. For each integer group size
    # bound X, Y and X+Y separately by the corresponding prefix sums.
    u -= 1
    v -= 1
    groups = {}
    for j in late:
        groups.setdefault(group(j), []).append(j)
    assert len(groups) == 4
    limits = []
    for ids in groups.values():
        minima = [accumulate(sorted(f(j) for j in ids), initial=0)
                  for f in (X.get,Y.get,lambda j:X[j]+Y[j])]
        limits.append([(n,x,y,z) for n,(x,y,z) in enumerate(zip(*minima))
                       if n<=48 and x<=u and y<=v])
    for split in product(*limits):
        n,x,y,z = map(sum,zip(*split))
        assert n != 48 or x > u or y > v or z > u+v
    print('48 hidden, exclusive endpoints in total microseconds: integer', LOW,
          'four-group relaxation', HIGH)


def main():
    if not __debug__:
        raise SystemExit('Enable assertions.')
    inset()
    for eta, free, simple in [(488000000,256,257), (490800000,257,257), (2400000000,288,288)]:
        pos, neg = options(eta)
        assert tails(pos,neg) == simple
        # A feasible Tails list proves the upper bound when it matches.
        # Otherwise the 48-hidden integral witness at LOW-1 still fits.
        assert simple == free or (eta <= LOW-1 and len(late)-48 == free)
        remaining = list(candidates(pos, neg, len(late)-free+1))
        if eta == 490800000:
            assert remaining == [(P,Q)] and integral_deficit(eta) == 149953
        else:
            assert not remaining
        print('eta',eta,'site pairs',len(pos)*len(neg),'after weighted tests',
              len(remaining),'optimum',free,'Tails',simple)
    print('PASS')


if __name__ == '__main__':
    main()
