"""Generate results/path_summary.csv and the body of tables/path.tex.

Run python -B experiments/path_summary.py from the supplement directory.
Only the 60-second checkpoint of the full 2025 and 2026 editions is used.
Free (1 s) selects pairs whose joint domains contain one second per instance.

All widths use integer eta on half-open intervals. Percentages give the
equal-pair mean of each width divided by the entire joint domain, even for
the promise columns. Differences in percentage points precede rounding.
Tight means equality with the optimum. Prior and Path measure where their
respective thresholds (One plus Gap, or the exchange path) certify kI.
Adding LP rounding certifies kI also when b+1=kI. A path decision on Tails
uses kT=kI, kT>=kI+2, or a path certificate for kI when kT=kI+1.
Promise means kc=b=kI=kT-1. Changes count interior jumps of the optimum
at a fixed Tails cost in this promise. Some and full refer respectively
to positive and complete coverage of the improvable side of such a jump.
Worst miss measures kI attainable but uncertified, on a whole pair domain.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ONE = 400_000_000
YEARS = (2025, 2026)


def rows(name):
    with (ROOT / (name + '.csv')).open(newline='') as stream:
        yield from csv.DictReader(stream)


def selected(name):
    for r in rows(name):
        key = tuple(int(r[c]) for c in ('year', 'i', 'j'))
        if key[0] in YEARS and int(r.get('c', 60)) == 60:
            yield key, {c: int(v) for c, v in r.items()}


def thresholds():
    # The threshold for h hidden records corresponds to cost m-h.
    exact = {}
    for key, r in selected('results/caps'):
        k = key, r['h']
        assert k not in exact
        exact[k] = r
    caps = defaultdict(dict)
    for key, r in selected('results/path_caps'):
        ref = exact.pop((key, r['h']))
        assert all(r[c] == ref[c] for c in ('n', 'm', 'F', 'overlap'))
        assert r['n'] == 400 and r['F'] <= r['base'] <= r['path'] <= ref['exact'] <= r['overlap'] <= ref['count']
        caps[key][r['m'] - r['h']] = {**ref, **r}
    assert not exact and len(caps) == 102
    for costs in caps.values():
        last = costs[max(costs)]
        assert last['h'] == 0 and last['base'] == last['count']
        for k in range(min(costs), max(costs)):
            a, b = costs[k], costs[k+1]
            assert a['h'] == b['h']+1 and a['F'] == b['F']
            assert a['path'] <= a['overlap'] <= b['path']
            assert a['path'] + b['path'] >= 2*a['overlap']
    return caps


def supported(costs, k, field, lo, hi):
    lower = costs[k-1][field] if k-1 in costs else costs[k]['F']
    return lower <= lo < hi <= costs[k][field]


def measures(caps):
    cuts = {}
    for key, r in selected('lp/breaks'):
        k = key, r['kI']
        assert k not in cuts and r['low'] <= r['split'] <= r['high']
        cuts[k] = r['low'], r['high'], r['split']
    widths, changes = defaultdict(Counter), defaultdict(Counter)
    spans, promise, fixed = {}, {}, set()
    last = {}
    for key, r in selected('results/tails_costs'):
        lo, hi, c, I, z, t = (r[col] for col in ('low', 'high', 'kc', 'kI', 'optimum', 'tails'))
        costs, d = caps[key], widths[key]
        cap = costs[I]
        assert lo == last.get(key, cap['F']) and r['m'] == cap['m']
        last[key] = hi
        for k, field in ((c, 'count'), (I, 'overlap'), (z, 'exact')):
            assert supported(costs, k, field, lo, hi)
        if lo <= ONE < hi:
            fixed.add(key)
        left, right, split = cuts[key, I]
        assert left <= lo < hi <= right
        a, end = spans.get((key, I), (lo, lo))
        assert end == lo
        spans[key, I] = a, hi

        # Each test is constant between successive endpoints in this union.
        e, p = cap['base'], cap['path']
        points = sorted({lo, hi} | {x for x in (e, p, split) if lo < x < hi})
        for l, u in zip(points, points[1:]):
            b = I - int(l < split)
            L = max(c, b)
            assert L <= I <= z <= min(t, b+1)
            prior, path = l < e, l < p
            assert not path or z == I
            flags = dict(kc_tight=c == z, b_tight=b == z, L_tight=L == z, kI_tight=I == z,
                         prior=prior, path=path, Tails_optimal=z == t,
                         prior_with_LP=prior or I == b+1, path_with_LP=path or I == b+1,
                         prior_with_Tails=prior or I == t, path_with_Tails=path or I == t,
                         path_decided=t != I+1 or path, path_d1_shorter=t == I+1 and path,
                         d1_optimal=t == I+1 and t == z,
                         d1_shorter_missed=t == I+1 and z < t and not path,
                         Tails_improvable=t > z, path_gain=path and not prior,
                         path_miss=z == I and not path)
            d['domain'] += u-l
            for col, flag in flags.items():
                d[col] += (u-l)*flag
            if c == b == I == t-1:
                # Reconstruct each interval and its clipped optimum breakpoint.
                a, end, cut = promise.get((key, t), (l, l, l))
                assert l == end
                if z < t:
                    assert cut == l
                    cut = u
                promise[key, t] = a, u, cut

    assert spans == {k: v[:2] for k, v in cuts.items()}
    roster = {tuple(int(r[c]) for c in ('year', 'i', 'j')) for r in rows('results/frozen_pairs')
              if int(r['year']) in YEARS}
    assert fixed == roster and len(fixed) == 38
    for key, r in selected('lp/switches'):
        t, l, u, cut = (r[c] for c in ('kT', 'low', 'high', 'cutoff'))
        assert promise.pop((key, t)) == (l, u, cut)
        cap, d, n = caps[key][t-1], widths[key], changes[key]
        assert min(u, max(l, cap['exact'])) == cut
        d['promise'] += u-l
        d['promise_improvable'] += cut-l
        n['levels'] += 1
        n['changes'] += int(l < cut < u)
        for col, threshold in [('prior', cap['base']), ('path', cap['path'])]:
            covered = max(0, min(u, threshold)-l)
            assert covered <= cut-l
            d['promise_'+col] += covered
            if l < cut < u:
                n[col+'_some'] += int(covered > 0)
                n[col+'_full'] += int(covered == cut-l)
    assert not promise and set(widths) == set(caps)
    for key, costs in caps.items():
        d = widths[key]
        assert last[key] == costs[max(costs)]['count']
        # Independent integration on the original capacity rows. At cost k
        # start at the preceding overlap threshold, ignoring Tails and LP.
        for test, field in [('prior', 'base'), ('path', 'path'), ('kI_tight', 'exact')]:
            lower = costs[min(costs)]['F']
            size = 0
            for k in sorted(costs):
                size += max(0, costs[k][field] - lower)
                lower = costs[k]['overlap']
            assert size == d[test]
        assert d['path'] - d['prior'] == d['path_gain']
        assert d['kI_tight'] - d['path'] == d['path_miss']
        assert d['path_decided'] + d['d1_shorter_missed'] + d['d1_optimal'] == d['domain']
    return widths, changes, fixed


def decimal(value, places=8):
    # Round the exact rational once, including when producing the two-place table.
    scale = 10**places
    whole, part = divmod(round(value*scale), scale)
    return f'{whole}.{part:0{places}d}'


def summarise(group, keys, widths, counts, reference):
    def pct(k, col):
        return Fraction(100*widths[k][col], widths[k]['domain'])
    fields = ('kc_tight b_tight L_tight kI_tight prior path Tails_optimal '
              'prior_with_LP path_with_LP prior_with_Tails path_with_Tails '
              'path_decided path_d1_shorter d1_shorter_missed d1_optimal Tails_improvable '
              'promise promise_improvable promise_prior promise_path path_gain path_miss').split()
    mean = {col: sum(pct(k, col) for k in keys)/len(keys) for col in fields}
    result = dict(group=group, pairs=len(keys))
    for col in fields:
        if col not in ('path_gain', 'path_miss'):
            result[col+'_pct'] = decimal(mean[col])
    for col in ('path_gain', 'path_miss'):
        k = max(sorted(keys), key=lambda key: pct(key, col))
        result[col+'_pp'] = decimal(mean[col])
        result[col+'_pairs'] = sum(widths[a][col] > 0 for a in keys)
        result['max_'+col+'_pp'] = decimal(pct(k, col))
        result['max_'+col+'_pair'] = '/'.join(map(str, k))
    for col in ('levels', 'changes', 'prior_some', 'prior_full', 'path_some', 'path_full'):
        result[col] = sum(counts[k][col] for k in keys)
        result[col+'_pairs'] = sum(counts[k][col] > 0 for k in keys)
    for col in ('kc_tight', 'b_tight', 'L_tight', 'kI_tight', 'Tails_optimal', 'promise', 'promise_improvable'):
        other = 'base_tight' if col == 'L_tight' else col
        assert decimal(mean[col]) == reference[other+'_pct']
    for col, alias in [('pairs', 'pairs'), ('levels', 'promise_levels'), ('changes', 'interior_transitions'),
                       ('changes_pairs', 'transition_pairs')]:
        assert result[col] == int(reference[alias])
    label = {'fixed38': 'Free (1 s)', 'all': 'All'}.get(group, group)
    line = ' & '.join([label, str(len(keys))] + [decimal(mean[col], 2) for col in fields[:7]]) + r' \\'
    return result, line


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    caps = thresholds()
    widths, counts, fixed = measures(caps)
    reference = {r['group']: r for r in rows('lp/summary')}
    groups = [('fixed38', fixed)] + [(str(y), {k for k in caps if k[0] == y}) for y in YEARS]
    groups.append(('all', set(caps)))
    results, lines = zip(*(summarise(g, keys, widths, counts, reference[g]) for g, keys in groups))
    all_pairs = results[-1]
    assert (all_pairs['changes'], all_pairs['path_some'], all_pairs['path_full']) == (708, 705, 280)
    with (ROOT / 'results/path_summary.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    table = [lines[0], r'\midrule', *lines[1:]]
    (ROOT / 'tables/path.tex').write_text('\n'.join(table)+'\n')
    print('\n'.join(table))
    print('Path reaches', all_pairs['path_some'], 'of', all_pairs['changes'],
          'improvable sides, including', all_pairs['path_full'], 'completely.')


if __name__ == '__main__':
    main()
