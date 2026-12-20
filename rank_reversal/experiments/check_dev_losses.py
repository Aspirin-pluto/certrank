"""Check the three one-second Horizon differences using raw records alone.

Run python -B experiments/check_dev_losses.py from the study root. Uses only
the Python standard library, independently of the compiled quota scans.
"""
from itertools import accumulate
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'par2'))
from check_witnesses import read, sweep, H, C, T

# Each value is the proposed maximum unrestricted omission count at 1 s.
TARGETS = {(2021,15,18):7, (2021,15,21):5, (2022,18,32):6}


def prefixes(group, limit):
    """Return (least total, least x, greatest x) for all quotas, retaining ties."""
    low = sorted(group)[:limit]
    high = sorted(group, key=lambda item:(item[0],-item[1]))[:limit]
    assert [t for t,x in low] == [t for t,x in high]
    def sums(values):
        return list(accumulate(values, initial=0))
    return list(zip(sums(t for t,x in low),
                    sums(x for t,x in low), sums(x for t,x in high)))


def bounds(lead, final, table):
    """Bound all choices by interpolation. Both extreme sums are attainable."""
    amount, low, high = map(sum, zip(*table))
    cap = min(lead-low, final-amount+high, (lead+final-amount)//2)
    witness = max(min(lead-x, final-amount+x) for x in (low,high))
    assert witness <= cap
    return witness, cap


def interior(lead, final, selection, quota, solved):
    """Find an interior witness via actual consecutive blocks in x order."""
    amount, low, high = map(sum, zip(*selection))
    score = 0
    for index, values in solved:
        n = quota[index]
        first = selection[index][1]
        for start in range(1, len(values)-n+1):
            x = low-first+sum(values[start:start+n])
            score = max(score, min(lead-x, final-amount+x))
            if score > T:
                return score
        low += selection[index][2]-first
    assert low == high
    return score


def inspect(key, cols, h):
    def price(t,z,left):
        return t if t <= z-left else 2*z
    def total(col,z=H,left=0):
        return sum(price(t,z,left) for t in col)
    a,b = sorted(cols, key=total, reverse=True)
    final = total(a)-total(b)
    assert final > T
    ell = C+1
    items = [(s,t) for s,col in enumerate((a,b)) for t in col if ell <= t <= H]
    knots = {ell,H} | {t for s,t in items}
    # A lead at or below T even on complete records cannot support a
    # strict one-second reversal. Include the public sites in this test.
    assert max(v for (z,left),v in sweep(a,b).items() if z-left<ell) <= T
    # For either rule it suffices to exhibit h0 omissions and exclude h0+1.
    # In the restricted case, deleting a selected record of greatest total
    # loss in either nonempty class preserves minimality for the smaller quota.
    restricted = [0,0]
    full = [0,0]
    cells = 0
    for z in sorted(knots):
        for left in (1,0):
            if (z,left) in ((ell,1),(H,0)):
                continue
            lead = total(b,z,left)-total(a,z,left)
            if lead <= T:
                continue
            # E and R, each partitioned by solver. Compute loss from the
            # definition of PAR-2 under the two adverse completions.
            groups = [[],[],[],[]]
            for s,t in items:
                actual = price(t,z,left)
                if s==0:
                    x,y = price(H,z,left)-actual, t-ell
                else:
                    x,y = actual-price(ell,z,left), H-t
                in_e = (s==0)==(t<=z-left)
                groups[2*int(not in_e)+s].append((x+y,x))
            E = prefixes(groups[0]+groups[1], h)
            R = prefixes(groups[2]+groups[3], h)
            for d in (0,1):
                for e in range(h+d):
                    r = h-1+d-e
                    if e>=len(E) or r>=len(R):
                        continue
                    cells += 1
                    value = bounds(lead, final, [E[e],R[r]])[d]
                    restricted[d] = max(restricted[d], value)

            # For a fixed four-way split, solved-by-z groups have constant
            # x+y, and each other group has constant x. For the latter,
            # minimising y therefore preserves every nondominated outcome.
            for i,group in enumerate(groups):
                fixed = 1 if i in (1,2) else 0
                assert len({item[fixed] for item in group}) <= 1
            solved = [(i,sorted(x for t,x in groups[i])) for i in (0,3)]
            tables = [prefixes(group,h+1) for group in groups]
            for d in (0,1):
                for i in range(h+d+1):
                    for j in range(h+d-i+1):
                        for k in range(h+d-i-j+1):
                            quota = i,j,k,h+d-i-j-k
                            if any(q>=len(t) for t,q in zip(tables,quota)):
                                continue
                            selection = [t[q] for t,q in zip(tables,quota)]
                            ends = bounds(lead, final, selection)
                            value = ends[d]
                            if d==0 and max(full[d],value) <= T < ends[1]:
                                value = max(value,interior(lead,final,selection,quota,solved))
                            full[d] = max(full[d], value)
    print(key, 'm', len(items), 'cells', cells, 'full h', h, full,
          'restricted h', h-1, restricted, flush=True)
    assert restricted[1] <= T < restricted[0]
    assert full[1] <= T < full[0]


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions.')
    print('Each pair of numbers gives a witness at h and an upper bound at h+1')
    print('on sites with complete earlier lead >', T, 'total microseconds.')
    found = set()
    for key, _, cols in read(ROOT):
        if key in TARGETS:
            inspect(key, cols, TARGETS[key])
            found.add(key)
    assert found == TARGETS.keys()
    print('PASS three one-record losses at a strict one-second margin')
