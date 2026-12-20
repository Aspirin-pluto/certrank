"""Time four complete scans, using only profiles.py's raw 2025/26 sources.

Run as python -B experiments/time_grid.py. No answer tables required.
Default: four rotations of the four pipeline orders in the same process.
"""
import os
for variable in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[variable] = '1'
import argparse
from collections import Counter, defaultdict
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter, process_time
import platform
import subprocess
import numpy
from fold import build, scan_pair, cases, inputs, ELL, H
from exchange_layers import bitsets, exchanges, run

def solve(folded, algorithm):
    ans = {}
    n = Counter()
    for key, _, cols in cases([2025, 2026]):
        n['pairs'] += 1
        for mode in ('Horizon', 'Free'):
            data, sites, floor, top = inputs(mode, cols)
            if top <= floor:
                continue
            n[mode] += 1
            table, branches, probes = scan_pair(data, sites, ELL, H, floor, folded)
            for h, row in enumerate(table):
                if row[0] <= floor:
                    continue
                best, tries, _, _ = run((row[2], row[1], branches.get(h, [])), algorithm)
                assert floor <= row[2] <= best <= row[1] <= row[0]
                n['searched'] += tries
                ans[mode, *key, h] = best
    return ans, n

def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repeat', type=int, default=4)
    repeat = p.parse_args().repeat
    assert repeat > 0
    print('OS', platform.system(), platform.machine(), 'Python', platform.python_version(),
          'NumPy',numpy.__version__, 'C++',subprocess.check_output(
              [os.environ.get('CXX', 'c++'),'--version'],text=True).splitlines()[0])
    print('One worker. Timings include raw read, screening, site generation, scan and exact search.')
    print('Compilation, imports, validation and reports excluded. All times in seconds.',flush=True)
    order = [('original/bitsets', 0, bitsets), ('original/layers', 0, exchanges),
             ('reduced/layers', 1, exchanges), ('reduced/bitsets', 1, bitsets)]
    elapsed, cpu = defaultdict(list), defaultdict(list)
    ref = None
    with TemporaryDirectory() as tmp:
        build(tmp)
        for rep in range(repeat):
            for name, folded, alg in order:
                wall0, cpu0 = perf_counter(), process_time()
                ans, n = solve(folded, alg)
                dt, cost = perf_counter()-wall0, process_time()-cpu0
                elapsed[name].append(dt)
                cpu[name].append(cost)
                if ref is None:
                    ref = ans
                assert (n['pairs'], n['Horizon'], n['Free']) == (402,108,102)
                assert len(ans)==22365 and ans==ref
                print(rep+1, name, 'wall', round(dt,5), 'CPU', round(cost,5),
                      'searched', n['searched'], 'thresholds', len(ans), flush=True)
            order = order[1:]+order[:1]
    for name in elapsed:
        print(name, 'median wall', round(median(elapsed[name]),5),
              'median CPU', round(median(cpu[name]),5))
    print('PASS identical threshold keys and values across all runs')

if __name__ == '__main__':
    main()
