"""Compare the count test with an upper bound computed after choosing quotas.

Run from the study root, after score_two.py:
    python -B experiments/after_split.py [--csv results/after_split.csv]

The input fixes each strict one-record window [low, high). Recompute the
integer quota caps on the original logs. Exact optima are used only to
check the resulting bounds and to count reference changes.
"""
import argparse
import csv
import os
import subprocess
import tempfile
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np
import frontier
from anchored import domain
from domain import Domain
from path_summary import ROOT, selected
from profiles import H, S, cases
from check_witnesses import sweep

C = 60*S
ELL = C+1
RESULTS = ROOT / 'results'


def windows(source):
    # P_h is the path cap. All selected windows must start at or above it.
    path = {}
    for mode, name in [('Horizon', 'anchor_caps'), ('Free', 'path_caps')]:
        for key, row in selected('results/'+name):
            path[mode, key, row['h']] = row['path']
    groups = defaultdict(dict)
    with source.open(newline='') as stream:
        for row in csv.DictReader(stream):
            mode = row.pop('mode')
            r = {k:int(v) for k,v in row.items()}
            key = r['year'], r['i'], r['j']
            h = r['h']
            assert h not in groups[mode,key]
            r['path'] = path[mode,key,h]
            assert r['path'] <= r['low'] < r['high']
            groups[mode,key][h] = r
    return groups


def inputs(mode, cols):
    if mode == 'Horizon':
        b, R, F, _, _, sites = domain(cols)
        return (cols[1-b], cols[b]), sites, F, R
    assert mode == 'Free'
    both = Domain(cols)
    F = max(both.signs(C))
    sites = sorted(((z, int(left), abs(g), int(g < 0))
                    for (z,left),g in sweep(*cols).items() if abs(g) > F),
                   key=lambda x: (x[0], -x[1]))
    return cols, sites, F, both.R


def residual(mode, cols, by_h, tmp):
    data, sites, F, R = inputs(mode, cols)
    points = np.asarray(sites, dtype=np.int64)
    runs = np.asarray([(v,k) for k,col in enumerate(data)
                       for v in col if ELL <= v <= H], dtype=np.int64)
    m = len(runs)
    out = np.zeros((m+1, 11), dtype=np.int64)
    counters = np.zeros(2, dtype=np.int64)
    # Passing a filename selects the full candidate pass of frontier.cpp.
    # Its count and endpoint tests only discard splits whose quota cap
    # cannot exceed Basic. The final filter discards caps <= Basic too.
    # Since Basic <= Path <= low, every cap above low is retained.
    file = Path(tmp)/'candidates.bin'
    frontier.lib(m, runs, len(sites), points, ELL, H, F, out, counters,
                 os.fsencode(file))
    result = {}
    largest = {}
    for h,r in by_h.items():
        assert r['domain'] == R-F and r['kI'] == m-h
        basic = max(F, int(out[h,2]), int(out[h,4]))
        assert basic <= r['path'] <= r['low'] < r['high'] <= out[h,3]
        result[h] = largest[h] = r['low']
    for row in np.fromfile(file, dtype=np.int64).reshape(-1,10):
        h, cap, _, _, i, j, *_ = map(int, row)
        if h not in by_h or cap <= by_h[h]['low']:
            continue
        largest[h] = max(largest[h], cap)
        if i+j > 2:
            result[h] = max(result[h], cap)
    # Every selected window lies below the largest quota cap. This also
    # checks that this maximizing cap was present in the candidate file.
    assert all(largest[h] == out[h,3] for h in by_h)
    return result


def compare(r, residual_cap):
    low, high = r['low'], r['high']
    def clip(v):
        return min(high, max(low, v))
    # Q covers i+j <= 2. The other splits can attain at most their quota
    # caps. Thus [shorter_to, after_from) is the remaining undecided part.
    shorter = clip(r['two'])
    before = max(shorter, clip(r['exceptional']))
    after = max(shorter, clip(residual_cap))
    assert (shorter, before) == (r['shorter_to'], r['optimal_from'])
    z = r['reference']
    assert shorter <= z <= min(before, after)
    return dict(r, residual_clipped=clip(residual_cap), after_from=after)


def report(mode, rows):
    def width(r, size):
        return Fraction(size, r['domain'])
    total = sum(width(r, r['high']-r['low']) for r in rows)
    print(mode, len(rows), 'windows')
    for label, field in [('Before', 'optimal_from'), ('After', 'after_from')]:
        closed = [r for r in rows if r[field] == r['shorter_to']]
        changed = sum(r['low'] < r['reference'] < r['high'] for r in closed)
        open_width = sum(width(r, r[field]-r['shorter_to']) for r in rows)
        print(' ', label, 'closed', len(closed), 'including', changed,
              'interior changes, resolved width',
              f'{float(100*(1-open_width/total)):.6f}%')
    # Compare both directions. A claim of universal dominance would not
    # follow just from the relative lengths of these intervals.
    print('  After closes additional windows',
          sum(r['optimal_from'] > r['shorter_to'] == r['after_from'] for r in rows),
          'before only',
          sum(r['after_from'] > r['shorter_to'] == r['optimal_from'] for r in rows))
    if mode == 'Horizon':
        [r] = [r for r in rows if (r['year'],r['i'],r['j'],r['h']) == (2026,6,14,42)]
        assert r['kI'] == 274 and r['low'] < r['two'] < r['high']
        assert r['two'] == r['after_from'] == r['reference'] == 811260000
        print('  2026 (6,14) h=42: Q = Z =', r['two'],
              'total microseconds,', r['two']/(400*S), 'seconds per instance')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', type=Path, default=RESULTS/'two_windows.csv')
    ap.add_argument('--csv', type=Path, help='Optional per-window output')
    args = ap.parse_args()
    groups = windows(args.input)
    output = []
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(frontier.__file__).with_suffix('.cpp')
        lib = Path(tmp)/'frontier.so'
        subprocess.run([os.environ.get('CXX','c++'), '-std=c++17', '-O3',
                        '-shared', '-fPIC', str(src), '-o', str(lib)], check=True)
        frontier.init(lib)
        for mode in ('Horizon', 'Free'):
            rows = []
            for key, _, cols in cases([2025,2026]):
                by_h = groups.pop((mode,key), None)
                if not by_h:
                    continue
                caps = residual(mode, cols, by_h, tmp)
                for h,r in by_h.items():
                    rows.append(compare(r, caps[h]))
            report(mode, rows)
            output.extend(dict(mode=mode, **r) for r in rows)
    assert not groups
    if args.csv:
        with args.csv.open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(output[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(output)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Keep Python assertions enabled.')
    main()
