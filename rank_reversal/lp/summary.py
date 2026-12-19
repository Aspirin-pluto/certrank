"""Run python -B lp/summary.py from the supplement, or use any working directory.

Input breaks.csv gives one LP cut per constant kI interval. Before split
b=kI-1, from split onward b=kI. Join by pair and kI, including empty sides.
All intervals are half open. Endpoint units are total microseconds (eta).
Divide by 400,000,000 for a mean margin in seconds per instance.

summary.csv uses the 60-second checkpoint. Fixed38 is a subset of all.
Each _pct is the equal-pair mean percentage of the entire joint domain.
Each _pp is a difference of those means, computed before rounding.
The four lower bounds kc, b, base=max(kc,b), kI are tight when equal to
the optimum and certify Tails when equal to kT. Tails_optimal compares
kT to the optimum. A decision uses equality with the lower bound or
kT>b+1. The latter is the shorter column. The d1 column means kT=kI+1.
Gains compare kI with base unless marked over_kc or over_b. Both decisions
use the same upper bound, so cert_gain is also the decision gain. The
_pairs counts record positive-length events on distinct solver pairs.
The promise is kc=b=kI=kT-1. Its two outcomes partition promise_pct.
Each level is one (year,i,j,kT) with nonempty promise interval.

switches.csv gives each such level once, in increasing margin order.
On [low,cutoff) the optimum is kT-1, on [cutoff,high) it is kT.
cutoff=low means no improvement, cutoff=high means always improvable.
An interior cutoff means both answers occur while all four costs stay fixed.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / 'results'
ONE = 400_000_000
YEARS = (2025, 2026)


def rows(path):
    with path.open(newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            key = tuple(int(r[col]) for col in ('year', 'i', 'j'))
            if key[0] in YEARS:
                yield key, r


def profiles():
    data = defaultdict(list)
    bounds = {}
    for key, r in rows(RESULTS / 'tails_costs.csv'):
        if int(r['c']) != 60:
            continue
        lo, hi, c, I, z, t = (int(r[col]) for col in
                               ('low', 'high', 'kc', 'kI', 'optimum', 'tails'))
        assert int(r['n']) == 400 and lo < hi and c <= I <= z <= min(t, I+1)
        if data[key]:
            prev = data[key][-1]
            assert prev[1] == lo and all(a <= b for a, b in zip(prev[2:], (c, I, z, t)))
        data[key].append((lo, hi, c, I, z, t))
        left, right = bounds.get((key, I), (lo, lo))
        assert right == lo
        bounds[key, I] = left, hi
    assert Counter(k[0] for k in data) == {2025: 76, 2026: 26}
    fixed = {k for k, p in data.items() if p[0][0] <= ONE < p[-1][1]}
    held = {k: r for k, r in rows(RESULTS / 'heldout_exact.csv') if r['initial_signs'] == '0'}
    assert len(fixed) == 38 and fixed == set(held) == {k for k, _ in rows(RESULTS / 'frozen_pairs.csv')}
    for key in fixed:
        z, t = next(r[-2:] for r in data[key] if r[0] <= ONE < r[1])
        assert (z, t) == (int(held[key]['free']), int(held[key]['tails']))

    cuts = {}
    for key, r in rows(HERE / 'breaks.csv'):
        lo, hi, I, split = (int(r[col]) for col in ('low', 'high', 'kI', 'split'))
        assert (key, I) not in cuts and bounds[key, I] == (lo, hi) and lo <= split <= hi
        cuts[key, I] = split
    if cuts.keys() != bounds.keys():
        raise SystemExit(f'Incomplete breaks.csv ({len(cuts)} of {len(bounds)} intervals). '
                         'Finish boundaries.py before running summary.py.')
    return data, cuts, fixed


def measure(key, profile, cuts):
    total = profile[-1][1] - profile[0][0]
    widths = Counter()
    levels = {}
    transitions = []
    prev = None
    for lo, hi, c, I, z, t in profile:
        split = min(hi, max(lo, cuts[key, I]))
        for l, u, b in ((lo, split, I-1), (split, hi, I)):
            if l == u:
                continue
            base = max(c, b)
            assert base <= I <= z <= min(t, b+1)
            promise = c == b == I == t-1
            flags = dict(kc_tight=c == z, b_tight=b == z, base_tight=base == z, kI_tight=I == z,
                         kc_cert=c == t, b_cert=b == t, base_cert=base == t, kI_cert=I == t,
                         Tails_optimal=z == t, shorter=t > b+1,
                         base_decided=base == t or t > b+1, kI_decided=I == t or t > b+1,
                         promise=promise, promise_improvable=promise and z < t,
                         promise_optimal=promise and z == t, d1=t == I+1)
            for name, flag in flags.items():
                widths[name] += (u-l) * flag
            if prev is not None:
                end, last_b, last_t, last_z, was_promised = prev
                assert end == l and last_b <= b
                if was_promised and promise and last_t == t and last_z != z:
                    assert (last_z, z) == (t-1, t)
                    transitions.append((t, l))
            prev = u, b, t, z, promise
            if promise:
                # Monotonicity forces one contiguous interval and at most one jump.
                left, end, cut = levels.get(t, (l, l, l))
                assert end == l
                if z < t:
                    assert cut == l
                    cut = u
                levels[t] = left, u, cut
            if key == (2026, 9, 10):
                for eta, expected in SATSUMA.items():
                    if l <= eta < u:
                        assert (c, b, I, z, t) == expected, (key, eta)

    interior = [(t, cut) for t, (l, u, cut) in levels.items() if l < cut < u]
    assert transitions == interior and len({t for t, _ in transitions}) == len(transitions)
    assert widths['promise_improvable'] == sum(cut-l for l, u, cut in levels.values())
    assert widths['promise_optimal'] == sum(u-cut for l, u, cut in levels.values())
    assert widths['promise'] == widths['promise_improvable'] + widths['promise_optimal']
    for prop in ('tight', 'cert'):
        widths[prop+'_gain'] = widths['kI_'+prop] - widths['base_'+prop]
        widths[prop+'_gain_over_kc'] = widths['kI_'+prop] - widths['kc_'+prop]
        widths[prop+'_gain_over_b'] = widths['kI_'+prop] - widths['b_'+prop]
    assert widths['cert_gain'] == widths['kI_decided'] - widths['base_decided']
    assert 0 <= widths['cert_gain'] <= widths['tight_gain']
    shares = {k: Fraction(v, total) for k, v in widths.items()}
    counts = dict(promise_levels=len(levels), interior_transitions=len(interior),
                  always_improvable_levels=sum(cut == u for l, u, cut in levels.values()),
                  never_improvable_levels=sum(cut == l for l, u, cut in levels.values()))
    assert len(levels) == len(interior) + counts['always_improvable_levels'] + counts['never_improvable_levels']
    for k in ('tight_gain', 'cert_gain', 'tight_gain_over_kc', 'cert_gain_over_kc',
              'tight_gain_over_b', 'cert_gain_over_b',
              'promise', 'promise_improvable', 'promise_optimal'):
        counts[k+'_pairs'] = int(widths[k] > 0)
    counts['transition_pairs'] = int(bool(interior))
    return shares, counts, levels


# Total microsecond thresholds for 1.220, 1.227, 5.900 and 6.000 seconds.
SATSUMA = {488_000_000: (256, 256, 256, 256, 257), 490_800_000: (256, 256, 256, 257, 257),
           2_360_000_000: (281, 287, 288, 288, 288), 2_400_000_000: (281, 288, 288, 288, 288)}


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    data, cuts, fixed = profiles()
    stats = {k: measure(k, p, cuts) for k, p in data.items()}
    satsuma = data[2026, 9, 10]
    assert satsuma[0][0] <= min(SATSUMA) < max(SATSUMA) < satsuma[-1][1]
    assert stats[2026, 9, 10][2][257] == (487_880_048, 491_245_024, 490_650_048)
    assert cuts[(2026, 9, 10), 288] == 2_377_911_826
    groups = [('all', set(data))] + [(str(y), {k for k in data if k[0] == y}) for y in YEARS]
    groups.append(('fixed38', fixed))
    summary = []
    for name, keys in groups:
        shares, counts, _ = stats[min(keys)]
        out = dict(group=name, pairs=len(keys))
        for col in shares:
            avg = 100 * sum(stats[k][0][col] for k in keys) / len(keys)
            suffix = '_pp' if '_gain' in col else '_pct'
            out[col + suffix] = f'{float(avg):.8f}'
        for col in counts:
            out[col] = sum(stats[k][1][col] for k in keys)
        summary.append(out)
    with (HERE / 'summary.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)
    with (HERE / 'switches.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('year', 'i', 'j', 'kT', 'low', 'high', 'cutoff'))
        for k in sorted(stats):
            for t, span in sorted(stats[k][2].items()):
                writer.writerow((*k, t, *span))
    print('Checked both editions, fixed sample and Satsuma. Wrote summary.csv and switches.csv.')
    for row in summary:
        print(row['group'], row['pairs'], 'pairs,', row['promise_levels'], 'promise levels,',
              row['interior_transitions'], 'transitions on', row['transition_pairs'], 'pairs')


if __name__ == '__main__':
    main()
