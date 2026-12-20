"""Recompute the Horizon experiment and the Tails decisions for both protocols."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
TESTS = [
    ('experiments/check_families.py', []),
    ('experiments/check_anchored.py', []),
    ('experiments/anchored.py', ['results/anchored.csv', 'results/anchor_caps.csv',
                                 'results/anchor_widths.csv']),
    ('experiments/anchor_reference.py', ['results/anchor_reference.csv',
                                         'results/anchor_order.csv',
                                         'results/anchor_reference.jsonl']),
    ('experiments/tails_decisions.py', ['results/tails_decisions.csv',
                                        'tables/tails_decisions.tex']),
    ('lp/anchor_lp.py', ['lp/anchor_breaks.csv']),
    ('lp/check_anchor_lp.py', []),
    ('lp/anchor_summary.py', ['results/anchor_lp.csv', 'results/anchor_decisions.csv']),
    ('experiments/horizon_row.py', ['tables/horizon.tex', 'tables/protocols.tex']),
    ('experiments/horizon_audit.py', []),
    ('experiments/horizon_misses.py', ['results/horizon_misses.csv']),
    ('experiments/check_stopping.py', []),
    ('experiments/horizon_middle.py', ['results/horizon_middle.csv']),
    ('experiments/horizon_budget.py', ['results/horizon_budget.csv']),
]

def main():
    if not __debug__:
        raise SystemExit('Enable Python assertions to run these checks.')
    t = time.monotonic()
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)/'study'
        shutil.copytree(ROOT, dest, ignore=shutil.ignore_patterns('__pycache__','.git','*.so','.venv*'))
        outputs = [name for _,files in TESTS for name in files]
        for name in outputs:
            (dest/name).unlink()
        for program, files in TESTS:
            print('Running',program,flush=True)
            args = ['--verify','--csv',files[0]] if program=='experiments/horizon_budget.py' else []
            if program=='experiments/horizon_middle.py':
                args = ['--csv',files[0]]
            subprocess.run([sys.executable,'-B',program,*args],check=True,cwd=dest,
                           env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
            for name in files:
                if (dest/name).read_bytes() != (ROOT/name).read_bytes():
                    raise SystemExit('Difference in '+name)
            if files:
                print('Matched',', '.join(files),flush=True)
    print(f'PASS {len(outputs)} files, {len(TESTS)} programs, {time.monotonic()-t:.1f} s')

if __name__ == '__main__':
    main()
