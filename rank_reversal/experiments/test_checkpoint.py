"""Exhaustive tests of PAR-2 hardness under the common checkpoint release.

Standard library only. Enumerates all disclosure patterns modulo equal times.
Evaluates PAR-2 on A's two extreme completions and its true table, each
paired with the public table of B. All scores and budgets are scaled to
integer multiples of 1/(2n+1). No optimiser or gain-matrix code is used.
"""
from collections import Counter
from itertools import combinations_with_replacement, product
from math import comb


def construction(source, b):
    r = len(source)
    V = sum(source)
    n = 30 * r - 1
    M = 1000 * r * (V + 1)
    ell = 3 * M
    c = ell - 1
    a = c - 1
    H = 6 * M - 25
    P = M + 76 - (V - b)
    w = list(source) + [0] * (8 * r)
    late = [ell + P + 3 * r * v for v in w] + [H-3] * (3 * r)
    early = [1] * (13 * r) + [c - 40] * r
    A = early + [None] * (n - len(early) - len(late))
    B = [a] * (27 * r) + [None] * (n - 27 * r)
    assert len(A) + len(late) == len(B) == n
    assert 0 < a < c < ell < H
    assert all(0 < t <= c for t in A + B if t is not None)
    assert all(ell <= t < H for t in late)
    assert all(9*M <= 10*(t-ell) <= 11*M for t in late if t != H-3)
    return n, a, ell, H, P, w, A, B, late


def check(source, b, all_smaller=False):
    r = len(source)
    K = 6 * r
    n, a, ell, H, P, w, A, B, late = construction(source, b)
    tau = H-3
    den = 2 * n + 1
    # Each pair marks a budget and whether this is the limit from below.
    events = sorted({a, ell, H, *late})
    sites = ([(h*den, False) for h in events]
             + [(h*den, True) for h in events[1:]]
             + [(tau*den - 1, False)])
    jump = sites.index((tau*den, True))
    end = sites.index((H*den, False))
    before = sites.index((tau*den-1, False))

    def score(t):
        return tuple(t*den if t is not None and
                     (t*den < h or (t*den == h and not left))
                     else 2*h for h, left in sites)

    scores = {t: score(t) for t in set(A + B + late + [ell, H])}

    def gap(a_runs, b_runs):
        # Group by each exact solve time, including failures (None).
        events = [(k, scores[t]) for t, k in b_runs.items()]
        events += [(-k, scores[t]) for t, k in a_runs.items()]
        return [sum(k * costs[i] for k, costs in events) for i in range(len(sites))]

    base_a, base_b = Counter(A), Counter(B)
    actual = gap(base_a + Counter(late), base_b)
    assert actual[before] < -n*den and actual[end] > n*den
    assert actual[jump] == (-30*r - 6*r*P - 3*r*b) * den
    assert actual[end] == actual[jump] + (3*r*tau - 6*r)*den
    assert not max(gap(base_a + Counter({H: len(late)}), base_b)) > n*den
    assert not min(gap(base_a + Counter({ell: len(late)}), base_b)) < -n*den

    # Aggregate fractional copies in units of 1/V. Hide b/V of each
    # source weight and fill the remaining mass with zero-weight entries.
    V = sum(source)
    zeros = ell + P
    fractional = Counter(late[:r])
    frac_hidden = Counter({t: q*b for t,q in fractional.items()})
    frac_hidden[zeros] = K*V - r*b
    assert sum(frac_hidden.values()) == K*V
    assert frac_hidden[zeros] <= 8*r*V
    def scale(c, x):
        return Counter({t:q*x for t,q in c.items()})
    shown_v = scale(base_a + Counter(late), V) - frac_hidden
    assert gap(shown_v + Counter({H: K*V}), scale(base_b,V))[end] == 30*r*den*V
    assert gap(shown_v + Counter({ell: K*V}), scale(base_b,V))[jump] == -30*r*den*V
    # A K+1 certificate works even on negative subset-sum instances.
    shown_extra = base_a + Counter(late) - Counter({zeros: K-1})
    extra_L = gap(shown_extra + Counter({H: K-1}), base_b)
    extra_U = gap(shown_extra + Counter({ell: K-1}), base_b)
    assert extra_L[end] == (30*r-3*r*b+H-ell-P)*den > n*den
    assert extra_U[jump] == (-30*r-3*r*b-P)*den
    assert extra_U[before] < -n*den
    truth = any(sum(v*i for v, i in zip(source, bits)) == b
                for bits in product([0, 1], repeat=r))
    wt = dict(zip(late, w))
    groups = Counter(late)
    patterns = 0
    multiplicity = 0
    feasible_free = feasible_fixed = False
    for hidden_counts in product(*(range(k+1) for k in groups.values())):
        length = len(late) - sum(hidden_counts)
        if length > K or (not all_smaller and length != K):
            continue
        patterns += 1
        mult = 1
        for count, h in zip(groups.values(), hidden_counts):
            mult *= comb(count, h)
        multiplicity += mult
        hidden = Counter(dict(zip(groups, hidden_counts)))
        j = hidden[tau]
        s = sum(wt[t]*h for t, h in hidden.items() if t != tau)
        shown = groups - hidden
        low_a = base_a + shown + Counter({H: sum(hidden_counts)})
        high_a = base_a + shown + Counter({ell: sum(hidden_counts)})
        lo = gap(low_a, base_b)
        hi = gap(high_a, base_b)
        assert all(l <= g <= u for l,g,u in zip(lo,actual,hi))
        rho = sum(hidden_counts)
        assert lo[end]-hi[jump] == (60*r-(rho-K)*(H-ell)-j*tau)*den
        assert all(v <= n*den for k, v in enumerate(lo) if k != end)
        assert (min(hi) < -n*den) == (hi[jump] < -n*den) == (hi[before] < -n*den)
        pos, neg = max(lo) > n*den, min(hi) < -n*den
        fixed = lo[end] > n*den and hi[before] < -n*den
        assert (pos and neg) == fixed == (length == K and j == 0 and s == b)
        if length == K:
            assert hi[jump] == (-30*r + 3*r*(s-b) + j*(2*tau-ell-P)) * den
            assert neg == (j == 0 and s <= b) == (hi[before] < -n*den)
            if not j:
                assert lo[end] == (30*r + 3*r*(s-b)) * den
                assert lo[sites.index((tau*den, False))] == hi[jump] + (3*r*tau-6*r*(2*tau-ell))*den
                assert pos == (s >= b)
                assert all(v <= n*den for k, v in enumerate(lo) if k != end)
        feasible_free |= pos and neg
        feasible_fixed |= fixed
    assert multiplicity == (sum(comb(12*r, k) for k in range(K+1))
                            if all_smaller else comb(12*r, K))
    assert truth == feasible_free == feasible_fixed
    return patterns, truth


def main():
    instances, grouped, yes = 0, 0, 0
    def run(source, b, smaller=False):
        nonlocal instances, grouped, yes
        x, y = check(source, b, smaller)
        instances += 1
        grouped += x
        yes += y
    for r in (1, 2, 3):
        for vs in combinations_with_replacement(range(1, 6), r):
            for b in range(1, sum(vs)):
                run(vs, b, r <= 2)
    for vs in ((2, 4, 6, 8), (2, 3, 7, 13), (1, 1, 1, 1, 1),
               (1, 2**60, 2**90), (10**26, 10**28)):
        for b in sorted({1, vs[0], sum(vs)//2, sum(vs)-1}):
            run(vs, b, len(vs) <= 2)
    print(f'PASS checkpoint (interior times): {instances} instances ({yes} yes), '
          f'{grouped} grouped disclosure patterns')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    main()
