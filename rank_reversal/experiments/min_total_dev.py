"""Fixed-Horizon development comparison for 2021–24.

Run python -B experiments/min_total_dev.py from the study root. The driver
solves the original four-quota problem and the per-cell minimum-total
restriction separately, directly from competition logs. It compares the
two maps only after both scans finish. --check-archive also runs both scans
on 2025–26 before reading the corresponding archived ceilings.
"""
import argparse
from collections import Counter, defaultdict
import csv
import ctypes as ct
from itertools import combinations, product
from math import gcd
import os
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

import anchored
import fold
from capacity import shifts
from exchange_layers import run
from min_total import check_small
from profiles import ROOT, S, H, cases

RESULTS = ROOT / 'results'
ONE = 400*S
FIELDS = 'mode year i j m F R h count minimum_total exact tails gap'.split()


def build(tmp):
    """Return the C++ search for the surviving one- or two-list queries."""
    src = Path(__file__).with_name('bounded_sums.cpp')
    so = Path(tmp)/'bounded_sums.so'
    subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++17', '-O3',
                    '-fPIC', '-shared', str(src), '-o', str(so)], check=True)
    search = ct.CDLL(str(so)).bounded_sums
    arr = np.ctypeslib.ndpointer(dtype=np.int64, flags='C_CONTIGUOUS')
    i, t = ct.c_int, ct.c_int64
    search.argtypes = [arr, i, i, i, i, t, t, t, t, ct.POINTER(t)]
    search.restype = t

    def bounded(branch, best):
        cap, groups, step, f, g, span = branch
        # Complement large quotas exactly as in the ordinary bitset solver.
        # The offsets from the minimum stay unchanged. Traverse the smaller
        # quota first and leave the two-pointer shortcut to the larger list.
        assert 1 <= len(groups) <= 2
        lists = sorted([shifts(v, k) for v, k in groups], key=lambda x:x[1])
        a, i = lists[0]
        b, j = lists[1] if len(lists)==2 else ([], 0)
        assert sum(sum(v[-k:])-sum(v[:k]) for v,k in lists) == span
        work = ct.c_int64(0)
        result = search(np.asarray(a+b, dtype=np.int64), len(a), i, len(b), j,
                        f, g, cap, best, ct.byref(work))
        assert best <= result <= cap
        return result, 0, work.value

    return bounded


def check_sums(bounded):
    """Compare with all subsets, including ties, complements and mixed grids."""
    rng = Random(13879)
    tested = 0
    for trial in range(2000):
        groups, possible = [], []
        step = 0
        for _ in range(1 + trial%2):
            n = rng.randint(2, 9)
            k = rng.randrange(1, n)
            v = sorted(rng.randrange(24)*rng.choice([1, 10, 10]) for _ in range(n))
            groups.append((v,k))
            possible.append({sum(c)-sum(v[:k]) for c in combinations(v,k)})
            step = gcd(step, *(x-v[0] for x in v))
        offsets = {sum(c) for c in product(*possible)}
        span = max(offsets)
        if not span:
            continue
        for diff in {1, span, rng.randint(1, span)}:
            g = rng.randint(-50, 50)
            f = g+diff
            def score(x):
                return min(f-x,g+x)
            cap = score(step*((diff+step)//(2*step)))
            expected = max(map(score, offsets))
            row = (cap, groups, step, f, g, span)
            for best in {g, max(g, expected-1), expected}:
                assert run((best, cap, [row]), bounded)[0] == expected
                tested += 1
    print('PASS bounded sums against enumeration on', tested, 'small queries', flush=True)


def solve(years, folded, bounded):
    """One raw-data scan. The original scan also computes the Tails baseline."""
    assert folded in (0, 2)
    answer = {}
    for year in years:
        stats = Counter()
        for key, _, cols in cases([year]):
            assert all(len(col)==400 for col in cols)
            stats['pairs'] += 1
            info = anchored.domain(cols)
            if info is None:  # no strict winner at H
                stats['ties'] += 1
                continue
            b, R, F, _, _, sites = info
            if R <= F:
                continue
            stats['joint'] += 1
            data = cols[1-b], cols[b]
            m = sum(fold.ELL <= t <= H for col in data for t in col)
            table, branches, _ = fold.scan_pair(data, sites, fold.ELL, H, F, folded)
            tail = anchored.tails(data, sites, F) if not folded else None
            assert len(table) == m+1
            for h, (count, upper, path, *_) in enumerate(table):
                assert F <= path <= upper <= count <= R
                if count == F:
                    continue
                value, calls, _, _ = run((path, upper, branches.get(h, [])), bounded)
                assert path <= value <= upper and (h or value == R)
                assert (*key, h) not in answer
                answer[*key, h] = (m, F, R, count, value,
                                   tail[h] if tail is not None else None)
                stats['rows'] += 1
                stats['searches'] += calls
        print(year, 'restricted' if folded else 'original', dict(stats), flush=True)
    return answer


def compare(full, restricted):
    """Join complete key sets. Report a positive gap as a strict ceiling loss."""
    assert full.keys() == restricted.keys()
    result = []
    for key, a in sorted(full.items()):
        b = restricted[key]
        m, F, R, count, exact, tails = a
        limited = b[4]
        assert a[:4] == b[:4]
        assert F <= limited <= exact <= count <= R
        assert F <= tails <= exact
        if key[-1] == 0:
            assert limited == tails == R
        result.append(('Horizon', *key[:3], m, F, R, key[-1], count,
                       limited, exact, tails, exact-limited))
    return result


def report(data):
    years = sorted({row[1] for row in data})
    for year in years + ['all']:
        subset = [row for row in data if year == 'all' or year == row[1]]
        groups = defaultdict(list)
        for row in subset:
            groups[row[1:4]].append(row)
        changed = [r for r in subset if r[-1]]
        print(year, 'strict losses', len(changed), 'of', len(subset),
              'rows on', len({r[1:4] for r in changed}), 'of', len(groups), 'pairs')
        extra = {}
        for key, rows in groups.items():
            F, R = rows[0][5:7]
            assert [r[7] for r in rows] == list(range(len(rows)))
            for col in (8,10,11):
                assert all(a[col] >= b[col] for a,b in zip(rows, rows[1:]))
            if F <= ONE < R:
                def hidden(which):
                    return max(r[7] for r in rows if r[which] > ONE)
                extra[key] = hidden(10)-hidden(9)
        print('  1 s joint', len(extra), 'larger minima',
              sum(d>0 for d in extra.values()), 'extra records', sum(extra.values()))
        if changed:
            r = max(changed, key=lambda x:x[-1])
            print('  max gap', r[1:4], 'h', r[7], 'from', r[10]/ONE,
                  'to', r[9]/ONE, 'mean seconds, gap', r[-1]/ONE)


def check_archive(data):
    """Read both 2025–26 Horizon references only after the computed maps exist."""
    def read(name):
        with (RESULTS/name).open(newline='') as fp:
            for r in csv.DictReader(fp):
                if r.get('mode', 'Horizon') == 'Horizon':
                    yield {k:int(v) for k,v in r.items() if k!='mode'}
    detail = list(read('anchor_caps.csv'))
    variant = list(read('min_total.csv'))
    assert len(data) == len(detail) == len(variant)
    for row, a, b in zip(data, detail, variant):
        values = dict(zip(FIELDS, row))
        for ref in (a, b):
            assert all(values[k] == v for k,v in ref.items() if k in values)
    print('PASS', len(data), 'Horizon rows against both 2025–26 archives', flush=True)


def main():
    if not __debug__:
        raise SystemExit('Enable assertions.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', type=Path, default=RESULTS/'min_total_dev.csv')
    parser.add_argument('--check-archive', action='store_true')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        fold.build(tmp)
        bounded = build(tmp)
        check_small()
        check_sums(bounded)
        years = range(2021, 2025)
        full = solve(years, 0, bounded)
        restricted = solve(years, 2, bounded)
        data = compare(full, restricted)
        report(data)
        if args.check_archive:
            later = [2025, 2026]
            check_archive(compare(solve(later, 0, bounded), solve(later, 2, bounded)))
    with args.csv.open('w', newline='') as stream:
        out = csv.writer(stream, lineterminator='\n')
        out.writerow(FIELDS)
        out.writerows(data)
    print('PASS', len(data), 'development rows, all bounds and matching domains')


if __name__ == '__main__':
    main()
