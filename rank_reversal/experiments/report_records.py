"""Check the Fixed curves and report scores at K and over all budgets."""
import csv
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY = ('year', 'i', 'j', 'p')
# The two exchange rules start from different lists. Keep the archive headers.
RULES = (
    ('Split', 'blocks'), ('Two', 'two'), ('Swap (from Two)', 'local'),
    ('Window', 'window'), ('Path', 'path'), ('Exact', 'exact'),
    ('Exchange from Split', 'swap'),
)


def table(name, *extra):
    rows = {}
    with (ROOT / 'audit' / f'{name}.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            key = tuple(int(row[k]) for k in KEY + extra)
            assert key not in rows, (name, key)
            rows[key] = {k: int(v) if v.lstrip('-').isdigit() else v
                         for k, v in row.items()}
    return rows


def join_curves():
    direct = table('direct_fixed')
    blocks = table('three_blocks', 'margin')
    frag = table('fragmentation', 'h')
    curve = table('record_curve', 'h')
    assert len(curve) == 16106 and len(direct) == 601
    assert len(blocks) == 1178 and len(frag) == 1768
    for name, fields in [('flexible', ('two', 'local')), ('local_records', ('swap',))]:
        extra = table(name, 'h')
        assert extra.keys() == curve.keys()
        for key, row in extra.items():
            curve[key].update({col: row[col] for col in fields})

    tasks = defaultdict(list)
    for key, row in curve.items():
        group = tasks[key[:4]]
        assert row['h'] == len(group) and row['k'] == row['m'] - row['h']
        assert row['blocks'] <= row['two'] <= row['local'] <= row['exact'] <= row['upper']
        assert row['blocks'] <= row['swap'] <= row['exact']
        assert max(row['path'], row['window']) <= row['exact']
        if group:
            last = group[-1]
            assert row['upper'] <= min(last['path'], last['window'])
            assert row['two'] <= last['two']
        group.append(row)
        if key[0] in (2025, 2026):
            f = frag[key]
            assert f['exact'] == row['exact'] and f['k'] == row['k']
            assert (f['segments'] <= 2) == (row['two'] == row['exact'])
            row['segments'] = f['segments']

    # 20260 is a separate 340-instance sensitivity analysis.
    assert {k for k in tasks if k[0] != 20260} == direct.keys()
    for key, d in direct.items():
        group = tasks[key]
        assert d['exact1'] == group[-1]['k']
        for margin in (1, 2):
            threshold = margin * d['n'] * 10**6
            for col in ('exact', 'blocks'):
                cost = min((r['k'] for r in group if r[col] > threshold), default=-1)
                assert cost == d[col + str(margin)]
            if d['exact' + str(margin)] >= 0:
                b = blocks[key + (margin,)]
                assert b['exact'] == d['exact' + str(margin)]
                row = next(r for r in group if r['k'] == b['exact'])
                assert (b['min_blocks'] <= 2) == (row['two'] > threshold)
    return tasks, blocks


def distribution(values):
    return ', '.join(f"{k} {'block' if k == 1 else 'blocks'} = {n}" for k, n in sorted(Counter(values).items()))


def report(rows):
    print(f'{"Rule":21} {">1 s":>6} {">2 s":>6} {"Matches":>8} {"Max loss":>13} '
          f'{"Mean loss":>13} {"Median loss":>13}')
    for rule, field in RULES:
        loss = [(r['exact'] - r[field]) / (r['n'] * 10**6) for r in rows]
        one, two = (sum(r[field] > t * r['n'] * 10**6 for r in rows) for t in (1, 2))
        print(f'{rule:21} {one:6} {two:6} {loss.count(0):8} {max(loss):13.9f} '
              f'{statistics.mean(loss):13.8f} {statistics.median(loss):13.9f}')
    gaps = [(r['upper'] - r['exact']) / (r['n'] * 10**6) for r in rows]
    print(f'Overlap upper bound minus Exact (s per instance), mean {statistics.mean(gaps):.8f}, '
          f'median {statistics.median(gaps):.9f}, max {max(gaps):.9f}')
    if 'segments' in rows[0]:
        print('Minimum blocks at the ceiling,', distribution(r['segments'] for r in rows))
        for limit in (4, 5):
            affected = [tuple(r[k] for k in KEY) for r in rows if r['segments'] >= limit]
            print(f'At least {limit} blocks in {len(affected)} rows, {len(set(affected))} tasks, '
                  f'{len({k[:3] for k in affected})} pairs')


def main():
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    tasks, blocks = join_curves()
    print('Fixed timeouts. K is the shortest length for a strict one-second margin.')
    print('Matches count exact ceilings. Loss is the ceiling minus the rule score in seconds per instance.')
    print('Table 1 uses Swap (from Two), stored in column local of flexible.csv.')
    print('Exchange from Split uses column swap of local_records.csv at the same budgets.')
    for label, years in [('2025-26', (2025, 2026)), ('2021-24', range(2021, 2025)),
                         ('2026 subset (340 instances, separate)', (20260,))]:
        curves = [v for key, v in tasks.items() if key[0] in years]
        print(f'\n{label} at K, {len(curves)} tasks')
        report([v[-1] for v in curves])
        rows = [r for v in curves for r in v]
        print(f'\n{label} over K through full disclosure, {len(rows)} task-budget combinations')
        report(rows)
        for t in (1, 2):
            counts = [v['min_blocks'] for k, v in blocks.items() if k[0] in years and k[-1] == t]
            if counts:
                print(f'Minimum blocks at the shortest length for >{t} s,', distribution(counts))
    print('PASS direct minima, block counts, score ranges and score inequalities.')


if __name__ == '__main__':
    main()
