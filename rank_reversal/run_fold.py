"""Rebuild both exchange searches from the logs and verify the study table."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
OUTPUTS = ('results/fold.csv', 'results/exchange_layers.csv', 'tables/search.tex')


def main():
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers', type=int, default=4)
    opt = p.parse_args()
    if opt.workers < 1:
        p.error('--workers must be positive')
    workers = ('--workers', str(opt.workers))
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        dest = stage/'study'
        shutil.copytree(ROOT, dest, ignore=shutil.ignore_patterns('__pycache__', '.git', '*.so', '.venv*'))
        for name in OUTPUTS:
            (dest/name).unlink()

        def run(script, *args):
            print('Running', script, flush=True)
            subprocess.run([sys.executable, '-B', 'experiments/'+script, *args], cwd=dest,
                           check=True, env={**os.environ, 'OPENBLAS_NUM_THREADS':'1',
                                            'OMP_NUM_THREADS':'1'})

        run('check_layers.py')
        run('check_fold.py')
        # Withhold threshold labels, LP outputs and table bodies from the new solver.
        for name in ('results', 'lp', 'tables'):
            (dest/name).rename(stage/name)
        run('fold.py', *workers, '--csv', str(stage/'fresh.csv'))
        for name in ('results', 'lp', 'tables'):
            (stage/name).rename(dest/name)
        (stage/'fresh.csv').rename(dest/OUTPUTS[0])
        # The matched ordinary-split study loads references in evaluate() after search.
        run('exchange_layers.py', *workers)
        run('score_fold.py')
        for name in OUTPUTS:
            if (dest/name).read_bytes() != (ROOT/name).read_bytes():
                raise SystemExit('Different result: ' + name)
            print('Matched', name)
        print('PASS reduced quotas and exchange layers: 2 data files and 1 table')


if __name__ == '__main__':
    main()
