"""Pairwise PAR-2 horizon reversal. Reproduce via python -B experiments/anchored.py.

For each pair B is the full-table winner at H, A the potential earlier winner.
Order at H fixed, require strictly opposite wins by more than the same margin.
All thresholds are total microseconds and all domains half-open.
"""
import csv
import os
import subprocess
import tempfile
from bisect import bisect_right
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np

from profiles import ROOT, S, H, cases
import frontier
import path_caps
from capacity import exact
from check_witnesses import sweep, C

ELL = C + 1
OUT = ROOT / "results"
ONE = 400 * S


def domain(cols):
    """Orient by the order at H, then compute the earlier and final leads."""
    gap = sweep(*cols)
    if gap[H, False] == 0:
        return None
    b = int(gap[H, False] < 0)
    a = 1 - b
    if b == 0:
        gap = {key: -v for key, v in gap.items()}
    B = -gap[H, False]
    assert B > 0
    early = [(z, int(left), v, 0) for (z, left), v in gap.items() if z-int(left) < H]
    R = min(B, max(z[2] for z in early))
    Amax = [H if C < t <= H else t for t in cols[a]]
    Bmin = [ELL if C < t <= H else t for t in cols[b]]
    public = sweep(Amax, Bmin)
    pa = max(v for (z, left), v in public.items() if z-int(left) < H)
    pb = sum(ELL if C < t <= H else t for t in cols[a]) - sum(H if C < t <= H else t for t in cols[b])
    F = max(0, pa, pb)
    # The earlier winner cannot have a positive public lead between ell and H.
    assert max(0, pa) == max([0]+[v for z, left, v, s in early if z-left < ELL])
    # Lead at any site can only shrink when some times remain hidden.
    # H- remains an early site, while H is the sole allowed final site.
    sites = [s for s in early if s[2] > F] + [(H, 0, B, 1)]
    return b, max(0, R), F, pa, pb, sites


def tails(cols, sites, F):
    """Tails, applying each prefix and suffix to its designated win.

    At each solver choice disclose all late times of the other solver.
    Prefix [0,r) alone must suffice for that solver's win. A hidden block of h
    must permit the other win. For each h the max-min is at the crossing.
    """
    clock, left, lead, winner = np.asarray(sites, dtype=np.int64).T
    stop = clock - left
    assert stop[-1] == H and np.all(stop[:-1] < H) and np.all(stop >= ELL)
    times = [sorted(t for t in x if C < t <= H) for x in cols]
    best = [F]*(sum(map(len, times))+1)
    for x, v in enumerate(times):
        d = len(v)
        own = winner == x
        opp = ~own
        z = clock[own]
        upper = np.where(stop[own] == H, H, 2*z)
        prefix = np.zeros(d+1, dtype=np.int64)
        np.cumsum(v, dtype=np.int64, out=prefix[1:])
        rank = np.searchsorted(np.array(v, dtype=np.int64), stop, side='right')

        def price(k, mask):
            n = np.minimum(k, rank[mask])
            return prefix[n] + 2*clock[mask]*(k-n)

        full = price(d, own)

        def before(r):
            return int((lead[own]+full-price(r, own)-(d-r)*upper).max())

        def after(r, h):
            return int((lead[opp]-price(r+h, opp)+price(r, opp)+h*ELL).max())

        P = [before(r) for r in range(d+1)]
        assert sorted(P) == P
        # One past the last possible pivot is the no-crossing sentinel.
        r = d+1
        for h in range(d+1):
            r = min(r, d-h+1)
            while r and P[r-1] >= after(r-1, h):
                r-=1
            if r > 0:
                best[h] = max(best[h], P[r-1])
            if r+h <= d:
                best[h] = max(best[h], after(r, h))
    assert best == sorted(best, reverse=True)
    return best


def caps(cols, sites, F, R):
    """Compute with the two independent count/overlap scans.

    Recompute every path witness and check the path against exact bitsets.
    """
    points = np.asarray(sites, dtype=np.int64)
    runs = np.asarray([(t, k) for k, col in enumerate(cols) for t in col if C < t <= H], dtype=np.int64)
    m = len(runs)
    raw = np.zeros((m+1, 11), dtype=np.int64)
    with tempfile.TemporaryDirectory() as tmp:
        zpath = os.fsencode(Path(tmp)/'remaining')
        frontier.lib(m, runs, len(points), points, ELL, H, F, raw, np.zeros(2, dtype=np.int64), zpath)
        candidates = np.fromfile(zpath, dtype=np.int64).reshape(-1, 10)
    opt = exact(raw, sites, cols, C, F, candidates)
    out = np.full((m+1, 11), -1, dtype=np.int64)
    out[:, :5] = F
    path_caps.scan(m, runs, len(points), points, ELL, H, F, out)
    assert np.all(out[:, 0] == raw[:, 0])
    assert np.all(out[:, 3] == np.maximum(F, raw[:, 3]))
    assert np.all(out[:, 1] == np.maximum(F, np.maximum(raw[:, 2], raw[:, 4])))
    assert np.all(out[:-1, 2]+out[1:, 2] >= 2*out[1:, 3])
    assert np.all(out[:-1, 2] >= out[1:, 2])
    assert np.all(out[:-1, 0] >= out[1:, 0])
    t = tails(cols, sites, F)
    result = []
    for h in range(m+1):
        c, e, p, i = map(int, out[h, :4])
        assert F <= e <= p <= opt[h] <= i <= c <= R
        assert F <= t[h] <= opt[h]
        if p > F:
            path_caps.replay(cols, points, h, out[h])
        if c > F:
            result.append((h, c, i, e, p, opt[h], t[h]))
    assert all(z == R for z in result[0][1:])
    return result


def compile_scans(tmp):
    for mod in (frontier, path_caps):
        src = Path(mod.__file__).with_suffix('.cpp')
        so = Path(tmp)/(src.stem+'.so')
        subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++17', '-O3', '-fPIC',
                        '-shared', str(src), '-o', str(so)], check=True)
        mod.init(so)


def one_win(cols, target, at_H, eta=ONE):
    """Cheapest one-sided prefix at a strict total margin of eta.

    Precondition: the corresponding complete table attains the win. Endpoints
    of omitted records are set against target. At H failures already cost 2H.
    """
    t = np.array(cols, dtype=np.int64)
    who = np.arange(2)[:, None] == target
    lost = (C < t) & (t <= H)
    adv = np.where(lost, np.where(who, H, ELL), t)

    def lead(t, z, cut):
        scores = np.where(t <= cut, t, 2*z)
        return np.where(who, -scores, scores)

    if at_H:
        ticks = [(H, False)]
    else:
        ticks = [pt for pt in sweep(*cols) if pt != (H, False)]
    best = int(lost.sum())+1
    for z, left in ticks:
        actual = lead(t, z, z-left)
        if actual.sum() <= eta:
            continue
        base = lead(adv, z, z-left)
        gains = (actual-base)[lost]
        assert np.all(gains >= 0)
        residual = eta-int(base.sum())
        assert residual >= 0
        restored = np.cumsum(np.sort(gains)[::-1])
        cost = int(np.searchsorted(restored, residual, side="right"))+1
        best = min(best, cost)
    assert 1 <= best <= int(lost.sum())
    return best


def measure(m, F, R, records):
    """Integrate each indicator on every elementary interval of a pair."""
    dist = Counter()
    limits = [list(reversed([r[j] for r in records])) for j in range(1, 7)]
    # Basic is tested at cost kI. The integration does not rely on its monotonicity.
    for j in [0, 1, 3, 4, 5]:
        assert limits[j] == sorted(limits[j])
    ends = sorted({F}.union(*limits))
    assert (ends[0], ends[-1]) == (F, R)
    fixed = [-1]*6

    def cost(which, eta):
        return m-len(records)+1+bisect_right(limits[which], eta)

    for l, u in zip(ends, ends[1:]):
        kc, kI, kP, kz, kT = (cost(t, l) for t in [0, 1, 3, 4, 5])
        assert kc <= kI <= kz <= kP <= kI+1 and kz <= kT
        basic = l < records[m-kI][3]
        path = kP == kI
        assert not basic or path
        assert not path or kz == kI
        d = kT-kI
        flags = dict(count_tight=kc == kz, quota_tight=kI == kz,
                   basic=basic, path=path, tail_opt=kT == kz, tail_proven=d == 0,
                   tail_shorter=kT > kz, path_shorter=path and kT > kz,
                   tail_d1=d == 1, tail_d1_basic=d == 1 and basic,
                   tail_d1_path=d == 1 and path, tail_d1_opt=d == 1 and kT == kz,
                   tail_d1_miss=d == 1 and not path and kT > kz, tail_d2=d >= 2,
                   tail_decided=d != 1 or path, path_gain=path and not basic)
        for name, flag in flags.items():
            dist[name] += (u-l)*flag
        dist['excess'] += (u-l)*(kT-kz)
        dist['domain'] += u-l
        if l <= ONE < u:
            fixed = [kz, kT, kc, kI, int(basic), kP]
    assert dist['domain'] == R-F
    assert dist['excess'] == sum(r[5]-r[6] for r in records)
    assert dist['path']-dist['basic'] == dist['path_gain']
    assert dist['path'] == sum(r[4]-F for r in records)-sum(r[2]-F for r in records[1:])
    assert dist['tail_decided']+dist['tail_d1_opt']+dist['tail_d1_miss'] == R-F
    return fixed, dist


def evaluate(job):
    key, _, cols = job
    m = sum(C < t <= H for col in cols for t in col)
    q = domain(cols)
    assert q is not None, "The full 2025 and 2026 editions have no horizon ties."
    b, R, F, pa, pb, sites = q
    state = int(pa > ONE)+int(pb > ONE) if R > ONE else -1
    fixed = [-1]*6
    limits = []
    widths = None
    if R > F:
        limits = caps((cols[1-b], cols[b]), sites, F, R)
        fixed, widths = measure(m, F, R, limits)
    assert (state == 0) == (fixed[0] >= 0)
    if state == 1:
        fixed[0] = one_win(cols, b, True) if pa > ONE else one_win(cols, 1-b, False)
    elif state == 2:
        fixed[0] = 0
    row = (*key, m, key[1+b], R, F, pa, pb, state, *fixed)
    return row, limits, widths


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    totals = {}
    with tempfile.TemporaryDirectory() as tmp, \
            (OUT/'anchored.csv').open('w', newline='') as stream, \
            (OUT/'anchor_caps.csv').open('w', newline='') as detail:
        compile_scans(tmp)
        w = csv.writer(stream)
        w.writerow(('year i j m winner R F public_early public_H initial_signs '
                    'exact tails count overlap basic path').split())
        z = csv.writer(detail)
        z.writerow('year i j m F R h count overlap basic path exact tails'.split())
        for job in cases([2025, 2026]):
            row, limits, width = evaluate(job)
            w.writerow(row)
            if limits:
                z.writerows([(*row[:4], row[6], row[5], *r) for r in limits])
                totals[row[:3]] = width
    with (OUT/'anchor_widths.csv').open('w', newline='') as f:
        w = csv.writer(f)
        names = list(next(iter(totals.values())))
        w.writerow(['year', 'i', 'j']+names)
        for k, v in totals.items():
            w.writerow([*k]+[v[n] for n in names])
    for tag in [2025, 2026, 'both']:
        sample = [v for k, v in totals.items() if tag == 'both' or tag == k[0]]
        improved = sum(v["path_gain"] > 0 for v in sample)
        print(tag, "domains", len(sample), "pairs improved by Path over Basic", improved)
        means = {n:sum(Fraction(v[n], v['domain']) for v in sample)/len(sample) for n in names}
        print(' '.join(f'{n}={float(v):.8f}' for n, v in means.items()))
        print('Path share of Basic residual', float(means['path_gain']/(1-means['basic'])))


if __name__ == '__main__':
    main()
