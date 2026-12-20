"""Read-only checks for the main tables and examples. Run from supplement root:
    python -B numbers9.py
The script checks the archived outcomes and interval lengths. It independently
replays the Reuse witnesses on the early raw columns. It does not regenerate
optima or re-run solvers. See run.py for the full computational reproduction.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from fractions import Fraction as Q
from itertools import accumulate
from pathlib import Path

S = 10**6
C, H, N = 60*S, 5000*S, 400
UNIT = N*S


def read(name):
    with Path('results', name + '.csv').open(encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f)


def key(row):
    return tuple(int(row[k]) for k in ('year', 'i', 'j'))


def index(name, keep=lambda r: True):
    out = {}
    for r in read(name):
        if keep(r):
            k = key(r)
            assert k not in out, (name, k)
            out[k] = r
    return out


def intervals(name):
    out = defaultdict(list)
    for row in read(name):
        k = key(row)
        if k[0] in (2025, 2026) and int(row['c']) == 60:
            r = {s: int(v) for s, v in row.items()}
            assert r['n'] == N and r['low'] < r['high']
            if out[k]:
                assert out[k][-1]['high'] == r['low'] and out[k][-1]['m'] == r['m']
            out[k].append(r)
    return out


def at(rows, eta):
    # Total strict margin in microseconds. The integer requirement is floor(eta)+1.
    found, = [r for r in rows if r['low'] <= eta < r['high']]
    return found


def fixed_samples():
    early = index('compare')
    paired = index('paired', lambda r: r['initial_signs'] == '0')
    fixed = index('heldout_exact', lambda r: r['initial_signs'] == '0')
    assert paired.keys() == early.keys()
    for k, r in early.items():
        assert all(paired[k][s] == r[s] for s in ('free', 'reuse'))
        r.update(peak=paired[k]['peak'], separate=paired[k]['individual'])
    for sample, filename, expected in [
        (early, 'intervals', (280, 96749, 89053, 88279, 88249, 228, 217, 262, 15, 218)),
        (fixed, 'frozen_pairs', (38, 12001, 10867, 10731, 10724, 30, 27, 35, 4, 31))
    ]:
        bounds = index(filename, lambda r: int(r['year']) != 20260)
        assert bounds.keys() == sample.keys()
        terms = []
        for k, row in sample.items():
            a, b, r, t, z = (int(row[s]) for s in ('peak', 'separate', 'reuse', 'tails', 'free'))
            u = min(a, b)
            assert int(bounds[k]['bound']) == z <= min(u, r, t)
            middle = bounds[k]['stage'] == 'middle'
            assert not middle or t == z
            terms.append((1, u, r, t, z, u > z, u > z and t == z, t == z, min(r,t)-z, middle))
        actual = tuple(map(sum, zip(*terms)))
        assert actual == expected, actual
        print('One second (pairs, restricted, Reuse, Tails, optimum, gain, hit, '
              'Tails optimal, better-rule excess, middle)', actual)
    status = index('matched')
    assert status.keys() == early.keys()
    labels = Counter(r['status'] for r in status.values())
    assert labels == dict(covered=94, range=83, discrete=102, exhaustive=1)
    bands = defaultdict(list)
    for r in read('bands'):
        k = key(r)
        if k in early and int(r['c']) == 60:
            bands[k].append({s: int(v) for s, v in r.items()})
    assert bands.keys() == early.keys() and sum(map(len, bands.values())) == 9026
    for k, rows in bands.items():
        one = at(rows, UNIT)
        assert one['m']-one['h'] == int(early[k]['free'])
        mode = status[k]['status']
        assert (mode == 'range') == any(r['overlap'] < r['high'] for r in rows)
        assert (mode == 'covered') == all(max(r['single'], r['spacing']) == r['high'] for r in rows)
    print('2021-24, count bound ever fails', labels['range'] + labels['discrete'], 'of', len(early))
    return early, fixed


def cross_check(fixed):
    curve, exact = intervals('tails_costs'), intervals('costs')
    assert curve.keys() == exact.keys() and len(curve) == 102
    assert {k for k, rs in curve.items() if rs[0]['low'] <= UNIT < rs[-1]['high']} == fixed.keys()
    for k, rs in curve.items():
        assert k in fixed or rs[0]['low'] > UNIT
        if k in fixed:
            one = at(rs, UNIT)
            assert one['tails'] == int(fixed[k]['tails'])
            assert one['kc'] == one['kI'] == one['optimum'] == int(fixed[k]['free'])
        zs = exact[k]
        assert (rs[0]['low'], rs[-1]['high']) == (zs[0]['low'], zs[-1]['high'])
        j = 0
        for r in rs:
            while zs[j]['high'] <= r['low']:
                j += 1
            assert zs[j]['low'] <= r['low'] < r['high'] <= zs[j]['high']
            assert all(zs[j][s] == r[s] for s in ('n', 'm', 'kc', 'kI', 'optimum'))
            assert 0 <= r['kc'] <= r['kI'] <= r['optimum'] <= r['tails'] <= r['m']
            assert r['optimum'] <= r['kI'] + 1
    count_fail = {k for k in fixed if any(r['kc'] < r['optimum'] for r in curve[k])}
    tails_fail = {k for k in fixed if any(r['optimum'] < r['tails'] for r in curve[k])}
    assert count_fail == tails_fail and len(count_fail) == 26
    assert sum(fixed[k]['tails'] == fixed[k]['free'] for k in tails_fail) == 23
    print('2025-26, count bound ever fails on fixed pairs', len(count_fail), 'of', len(fixed))
    return curve


def report(label, sample, expected):
    # Each pair has unit weight regardless of the length of its joint domain.
    def measure(test):
        return sum(Q(sum(r['high']-r['low'] for r in rows if test(r)),
                     rows[-1]['high']-rows[0]['low']) for rows in sample)/len(sample)

    def share(p, q):
        return measure(lambda r: r[p] == r[q])

    def any_count(fn):
        return sum(any(fn(r) for r in rows) for rows in sample)

    def worst(p, q):
        return max(r[p]-r[q] for rows in sample for r in rows)

    props = [share('optimum', k) for k in ('kc', 'kI')] + [
        share('tails', k) for k in ('kc', 'kI', 'optimum')]
    result = (len(sample), *(round(float(100*p), 2) for p in props),
              worst('optimum', 'kc'), worst('optimum', 'kI'), worst('tails', 'optimum'),
              any_count(lambda r: r['optimum'] > r['kc']),
              any_count(lambda r: r['optimum'] > r['kI']),
              any_count(lambda r: r['tails'] == r['kI'] > r['kc']),
              any_count(lambda r: r['tails'] == r['optimum'] > r['kI']))
    assert result == expected, (label, result)
    print(label, result, 'certificate gain and residual gap in percentage points',
          *(round(float(100*(p-q)), 6) for p, q in ((props[3],props[2]),(props[4],props[3]))))


    regimes = [
        measure(lambda r: r['tails'] == r['kc']),
        measure(lambda r: r['tails'] == r['kI'] > r['kc']),
        measure(lambda r: r['tails'] == r['optimum'] > r['kI']),
        measure(lambda r: r['tails'] > r['optimum'])]
    gaps = [measure(lambda r: min(2, r['tails']-r['kI']) == gap) for gap in range(3)]
    one_loss = measure(lambda r: r['tails']-r['kI'] == 1 and r['tails'] > r['optimum'])
    assert sum(regimes) == sum(gaps) == 1
    assert regimes[0] == props[2] and sum(regimes[:2]) == gaps[0] == props[3]
    assert sum(regimes[:3]) == props[4] and regimes[2]+one_loss == gaps[1] > 0
    assert regimes[3] == one_loss + gaps[2]
    # Condition the equal-pair measure once, after averaging domain fractions.
    # This is not a mean of pairwise conditional proportions.
    conditional = (one_loss/gaps[1], regimes[2]/gaps[1])
    percentages = tuple(tuple(round(float(100*x),6) for x in group)
                        for group in (regimes, gaps, conditional))
    assert percentages == {
        'Free (1 s)': ((78.693028,2.459359,0.094400,18.753214),
                  (81.152387,9.990043,8.857571), (99.055060,0.944940)),
        'All': ((70.480885,2.167264,0.084401,27.267450),
                (72.648149,10.601733,16.750118), (99.203892,0.796108)),
        '2025': ((69.144369,1.622512,0.066764,29.166355),
                 (70.766881,9.485358,19.747761), (99.296140,0.703860)),
        '2026': ((74.387625,3.759616,0.135957,21.716802),
                 (78.147240,13.864980,7.987779), (99.019419,0.980581))
    }[label], percentages
    print(label, 'percentages (T=c, T=I>c, T=opt>I, T>opt), (T-I=0,1,2+), '
          '(suboptimal, optimal | T-I=1)', *percentages)


def examples(curve, fixed):
    k = (2026, 9, 10)
    assert (int(fixed[k]['m']), int(fixed[k]['peak'])) == (304, 289)
    for seconds, expected in [('1', (254,254,254,254)), ('1.220', (256,256,256,257)), ('1.227', (256,256,257,257)),
                              ('6', (281,288,288,288)), ('7.75', (281,291,291,293))]:
        r = at(curve[k], Q(seconds)*UNIT)
        actual = tuple(r[p] for p in ('kc','kI','optimum','tails'))
        assert actual == expected
        print('Satsuma', seconds, actual, 'in [%d,%d) total microseconds' % (r['low'],r['high']))
    for eta, value in [(16647920001, 317), (16647920002, 318)]:
        r = at(curve[2026,0,1], eta)
        assert (r['kc'], r['kI'], r['optimum']) == (317, 317, value)


def raw_columns(year):
    name, part = {2021: ('r_main.csv', slice(3,None)), 2022: ('main-seq.csv', slice(4,None)),
                  2023: ('results_main_detailed.csv', slice(1,-1)),
                  2024: ('detailed_main.csv', slice(1,-1))}[year]
    with (Path('data/raw')/f'sc{year}'/name).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        headings = next(reader)[part]
        data = [r[part] for r in reader if r]

    def time(s):
        v = 2*H if s.strip() in ('timeout', 'unverified') else Decimal(s)*S
        assert v == int(v) and (0 < v <= H or v == 2*H)
        return int(v)

    assert len(data) == N
    return [list(map(time, col)) for name, col in zip(headings,zip(*data))
            if name != 'CaDiCaL_Stability_HC']


def reuse(early):
    # The archived prefix algorithm breaks equal gains by stable record ID.
    # We audit the resulting lists, not invariance of that rule under reordering.
    # Recompute the earliest maximum guaranteed lead *after* fixing each list.
    witnesses = index('window_round', lambda r: int(r['missing']) == 2)
    assert witnesses.keys() == early.keys()
    data = {y: raw_columns(y) for y in range(2021, 2025)}
    total = middle = 0
    den = 2*N+1
    for k, r in witnesses.items():
        year, i, j = k
        columns = data[year][i], data[year][j]
        times = [x for pair in zip(*columns) for x in pair]
        chosen = list(map(int, r['reuse_ids'].split()))
        late = {o for o, t in enumerate(times) if C < t <= H}
        hidden = late-set(chosen)
        assert set(chosen) <= late and len(chosen) == len(set(chosen)) == int(early[k]['reuse'])
        assert len(hidden) == int(early[k]['reuse_hidden'])
        events = {30*S, C+1, H} | {t for t in times if 30*S <= t <= H}
        sites = [(t, left) for t in sorted(events) for left in (1,0) if t > 30*S or not left]

        def scores(side, unknown):
            values = sorted(unknown if rid in hidden else times[rid] for rid in range(side,2*N,2))
            sums = list(accumulate(values, initial=0))
            for t, left in sites:
                m = bisect_right(values, t-left)
                yield sums[m]+2*t*(N-m)

        for w, field in [(0,'reuse_p801'),(1,'reuse_q801')]:
            gaps = [b-a for a,b in zip(scores(w,H), scores(1-w,C+1))]
            best = max(gaps)
            t, left = sites[gaps.index(best)]
            assert best > UNIT and t*den-left == int(r[field])
        p, q = int(r['reuse_p801']), int(r['reuse_q801'])
        n = sum(o % 2 == int(p>q) and min(p,q) < den*times[o] <= max(p,q) for o in hidden)
        assert n == int(early[k]['reuse_middle'])
        total += len(hidden)
        middle += n
    assert (middle, total) == (35660, 35967)
    print('Reuse at post-selection maximum-guarantee witnesses', middle, 'of', total)


def main():
    if not __debug__:
        raise SystemExit('Run Python with assertions enabled.')
    early, fixed = fixed_samples()
    curve = cross_check(fixed)
    print('Columns: pairs, % optimal at count and four-group bounds, % Tails at each '
          'bound and optimal, max count deficit / four-group deficit / Tails excess, '
          'pairs with count deficit / four-group deficit / added certification / '
          'optimal Tails missed by four groups')
    report('Free (1 s)', [curve[k] for k in fixed], (38,93.07,99.91,78.69,81.15,81.25,10,1,17,26,24,11,24))
    report('All', list(curve.values()), (102,92.65,99.92,70.48,72.65,72.73,16,1,30,77,69,30,68))
    report('2025', [v for k,v in curve.items() if k[0]==2025],
           (76,94.10,99.93,69.14,70.77,70.83,16,1,30,54,47,19,46))
    report('2026', [v for k,v in curve.items() if k[0]==2026],
           (26,88.42,99.86,74.39,78.15,78.28,10,1,6,23,22,11,22))
    examples(curve, fixed)
    reuse(early)
    print('PASS')


if __name__ == '__main__':
    main()
