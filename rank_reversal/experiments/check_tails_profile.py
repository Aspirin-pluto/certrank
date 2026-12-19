"""Compare the Tails thresholds with direct two-pass searches on small clocks."""
from collections import Counter
from functools import lru_cache
from itertools import combinations_with_replacement, product
from random import Random

from tails_profile import thresholds


def check_clock(tables, a, c, H, stats):
    # Every affine piece ends at an integer. Include H and its left limit.
    sites = [(p, left) for p in range(a, H+1) for left in (0, 1) if p > a or not left]

    @lru_cache(None)
    def prices(times):
        return tuple(sum(t if t < p or (t == p and not left) else 2*p for t in times)
                     for p, left in sites)

    def lead(winner, loser):
        return max(b-a for a, b in zip(prices(winner), prices(loser)))

    for cols in tables:
        stats['tables'] += 1
        late = [tuple(sorted(t for t in col if c < t <= H)) for col in cols]
        known = [tuple(t for t in col if not c < t <= H) for col in cols]
        sizes = list(map(len, late))
        m = sum(sizes)
        least = [k+(c+1,)*d for k, d in zip(known, sizes)]
        worst = [k+(H,)*d for k, d in zip(known, sizes)]
        F = max(lead(worst[s], least[1-s]) for s in (0, 1))
        R = min(lead(cols[s], cols[1-s]) for s in (0, 1))
        if F >= R:
            continue
        stats['domains'] += 1
        stats['horizon'] += any(H in col for col in cols)
        stats['ties'] += any(len(set(t)) < len(t) for t in late)
        stats['empty_side'] += min(sizes) == 0
        expected = [F]*(m+1)
        for eta in range(F, R):
            # Integral score sums make this exact on [eta, eta+1).
            stats['intervals'] += 1
            keep = []
            for s in (0, 1):
                base, x, d, other = known[s], late[s], sizes[s], cols[1-s]
                for r in range(d+1):
                    if lead(base+x[:r]+(H,)*(d-r), other) > eta:
                        break
                else:
                    raise AssertionError('Missing first win under full disclosure')
                for k in range(d-r+1):
                    hidden = d-r-k
                    if lead(other, base+x[:r]+(c+1,)*hidden+x[d-k:]) > eta:
                        keep.append(hidden)
                        break
                else:
                    raise AssertionError('Missing second win under full disclosure')
            stats['left'] += keep[0] > keep[1]
            stats['right'] += keep[1] > keep[0]
            for h in range(max(keep)+1):
                expected[h] = eta+1
        got = list(thresholds([list(x) for x in cols], a, c, H, F))
        assert got == expected, (cols, a, c, H, F, R, expected, got)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    stats = Counter()
    for n, a, c, H in [(3, 1, 1, 5), (3, 2, 2, 6), (2, 1, 3, 8)]:
        rows = list(combinations_with_replacement(range(1, H+2), n))
        check_clock(product(rows, repeat=2), a, c, H, stats)
    rng = Random(5127)
    for a, c, H in [(1, 3, 10), (4, 6, 15)]:
        tables = [tuple(tuple(rng.choices(range(1, H+2), k=6)) for _ in (0, 1))
                  for _ in range(600)]
        check_clock(tables, a, c, H, stats)
    assert all(stats[k] for k in ('empty_side', 'ties', 'horizon', 'left', 'right'))
    print('PASS Tails, exhaustive two-pass checks', dict(stats))
