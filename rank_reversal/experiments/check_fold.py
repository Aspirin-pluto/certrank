"""Exhaustive checks of folded quotas on small PAR-2 logs.

Recompute the two worst-case leads for every hidden subset of each log.
At each eligible pair of sites and each (e,r), compare the entire frontier
of nondominated lead pairs before and after folding. No quota solver is
used by the reference calculation. Supply check(scan) to compare profiles
whose first columns are count, upper bound and attained lower bound.
"""
from collections import defaultdict
from itertools import combinations
from check_two import _examples, _score, _sites


def _leads(cols, late, site, ell, H):
    """Direct PAR-2 scores with only the hidden records moved to endpoints."""
    z, left, lead, winner = site
    signed = []
    for mask in range(1 << len(late)):
        columns = [list(col) for col in cols]
        for bit, (s, row) in enumerate(late):
            if mask & (1 << bit):
                columns[s][row] = H if s == winner else ell
        scores = [sum(_score(t, z, left) for t in col) for col in columns]
        signed.append(scores[1-winner] - scores[winner])
    assert signed[0] == lead and all(g <= lead for g in signed)
    return signed


def _frontier(pairs):
    """Keep a point iff no different point weakly improves both coordinates."""
    best = None
    result = []
    for x, y in sorted(set(pairs), reverse=True):
        if best is None or y > best:
            result.append((x, y))
            best = y
    return result


def _masks(bits, k):
    if 0 <= k <= len(bits):
        for choice in combinations(bits, k):
            yield sum(choice)


def _pair(cols, late, a, b, first, second, ell, H, C, Z, without):
    p, pl, gp, A = a
    q, ql, gq, B = b
    # Identical solve times are different records. A bit identifies a row.
    seen, unseen = [[], []], [[], []]
    for index, (s, row) in enumerate(late):
        group = seen if cols[s][row] <= p-pl else unseen
        group[s].append(1 << index)

    def loss(bit):
        return gq-second[bit]

    def by_loss(bits):
        # Tuple sorting puts A before B, irrespective of the column order.
        return sorted(bits, key=lambda bit: (loss(bit), bit in B_bits))

    B_bits = set(seen[B]+unseen[B])
    zeros = [bit for bit in unseen[B] if loss(bit) == 0]
    paid = by_loss([bit for bit in unseen[B] if loss(bit) > 0])
    middle = by_loss(unseen[A])
    E = by_loss(seen[A]+unseen[B])
    R = by_loss(unseen[A]+seen[B])
    aug = seen[A]+zeros
    E_mask = sum(E)
    dp = _score(H, p, pl)-_score(ell, p, pl)
    assert all(first[bit] == gp-dp for bit in zeros)

    # All subsets, with no exchange or sorted-prefix restrictions.
    truth = defaultdict(list)
    for hidden in range(1 << len(late)):
        h = hidden.bit_count()
        e = (hidden & E_mask).bit_count()
        truth[e, h-e].append(hidden)
        z = min(first[hidden], second[hidden])
        Z[h] = max(Z[h], z)
        for bitset, profile in zip((sum(paid), sum(seen[B]), sum(zeros)), without):
            if not hidden & bitset:
                profile[h] = max(profile[h], z)

    for (e, r), masks in truth.items():
        # Compute the count bound independently from the two subset minima.
        u = max(first[mask] for mask in masks)
        v = max(second[mask & ~E_mask] for mask in masks)
        cap = min(u, v, (gp+v-e*dp)//2)
        C[e+r] = max(C[e+r], cap)
        s_e = sum(bit in paid for bit in E[:e])
        t_r = sum(bit in B_bits for bit in R[:r])
        folded = []
        for lam in range(s_e+1):
            fixed = sum(paid[:lam])
            for choice in _masks(aug, e-lam):
                for j in range(t_r+1):
                    if r-j > len(middle):
                        continue
                    base = fixed | choice | sum(middle[:r-j])
                    for early in _masks(seen[B], j):
                        hidden = base | early
                        assert hidden.bit_count() == e+r
                        assert (hidden & E_mask).bit_count() == e
                        folded.append((first[hidden], second[hidden]))
        raw = _frontier((first[k], second[k]) for k in masks)
        assert _frontier(folded) == raw, (cols, a, b, e, r, raw, folded)
    return len(truth)


def _profiles(cols, sites, ell, H, F):
    late = [(s, row) for s, col in enumerate(cols)
            for row, t in enumerate(col) if ell <= t <= H]
    leads = {site:_leads(cols, late, site, ell, H) for site in sites}
    C, Z = ([F]*(len(late)+1) for _ in range(2))
    without = [[F]*(len(late)+1) for _ in range(3)]
    pairs = counts = 0
    for a,b in combinations(sites, 2):
        if a[3] == b[3]:
            continue
        pairs += 1
        counts += _pair(cols, late, a, b, leads[a], leads[b], ell, H, C, Z, without)
    assert all(z <= c for z,c in zip(Z,C))
    return C, Z, without, pairs, counts


def check(scan=None):
    # H=12, ell=3, a=c=2. A failure is stored as 2H.
    # For each case: (A, B, public floor, optimum, best omitting no record
    # of the indicated class). The classes are positive-y B after p,
    # B by p and zero-y B after p, respectively.
    examples = [
        ([6,6,24], [9,10,10], 0, 5, 4),
        ([2,8,11,24], [8,9,9,10], 4, 5, 4),
        ([6,6,24], [9,10,12], 0, 5, 3),
    ]
    tests = [((a,b), 3, 12, F, True) for a,b,F,_,_ in examples]
    tests.extend(_examples())
    profiles = rows = pairs = counts = 0
    for index, (cols, ell, H, F, fixed) in enumerate(tests):
        sites = [s for s in _sites(cols, ell, H, fixed) if s[2] > F]
        if len({s[3] for s in sites}) < 2:
            continue
        C, Z, without, n, k = _profiles(cols, sites, ell, H, F)
        if index < len(examples):
            assert (Z[1], without[index][1]) == examples[index][-2:]
        if scan is not None:
            obs = list(scan(cols, sites, ell, H, F))
            assert len(obs) == len(C)
            for h, row in enumerate(obs):
                c, upper, lower = map(int, row[:3])
                assert c == C[h] and lower <= Z[h] <= upper, (cols, sites, h, row, C[h], Z[h])
                if len(row)>3:assert int(row[3])==Z[h], (cols,sites,h,row,Z[h])
        profiles += 1
        rows += len(C)
        pairs += n
        counts += k
    print('PASS folded quotas:', profiles, 'logs,', rows, 'omission counts,',
          pairs, 'site pairs,', counts, '(site pair, e, r) frontiers,',
          'with scan comparison' if scan else 'enumeration only')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    import tempfile
    import fold
    with tempfile.TemporaryDirectory() as tmp:
        fold.build(tmp)
        check(fold.check_scan)
