"""Rebuild the two-early-solve study in a temporary directory."""
import argparse
import csv
import os
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
TABLE = 'tables/two.tex'


def rows(study):
    with (study/'results/after_split.csv').open(newline='') as f:
        archive=list(csv.DictReader(f))
    for mode,n in [('Horizon',108),('Free',102)]:
        data=[{k:int(v) for k,v in r.items() if k!='mode'}
              for r in archive if r['mode']==mode]
        def count(field):
            return sum(r['shorter_to']==r[field] for r in data)
        changed=sum(r['low']<r['shorter_to']==r['optimal_from']<r['high'] for r in data)
        stable=sum(r['low']==r['shorter_to']==r['optimal_from'] for r in data)
        assert stable+changed==count('optimal_from')
        share=sum(Fraction(r['high']-r['low'],r['domain']) for r in data)/n
        vals=[mode,len(data),f'{float(100*share):.3f}',count('raw_optimal_from'),
              stable,changed,stable+changed,count('after_from')]
        yield ' & '.join(map(str,vals))+r' \\'


def main():
    if not __debug__:raise SystemExit('Python assertions must be enabled.')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers',type=int,default=4)
    opt=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/'study'
        shutil.copytree(ROOT,dest,ignore=shutil.ignore_patterns('__pycache__','.git','*.so','.venv*'))
        files=['results/two_early.csv','results/two_windows.csv','results/after_split.csv',TABLE]
        for f in files:(dest/f).unlink()
        def run(script,*args):
            print('Running',script,flush=True)
            subprocess.run([sys.executable,'-B','experiments/'+script,*args],check=True,cwd=dest,
                           env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
        run('check_two.py')
        # Withhold all archived results and LP outputs from the raw-log calculation.
        (dest/'results').rename(Path(tmp)/'labels')
        (dest/'lp').rename(Path(tmp)/'lp')
        run('two_early.py','--workers',str(opt.workers),'--csv',str(Path(tmp)/'fresh.csv'))
        (Path(tmp)/'labels').rename(dest/'results')
        (Path(tmp)/'lp').rename(dest/'lp')
        (Path(tmp)/'fresh.csv').rename(dest/files[0])
        run('score_two.py')
        run('after_split.py','--csv',files[2])
        (dest/TABLE).write_text('\n'.join(rows(dest))+'\n',encoding='utf-8')
        for f in files:
            if (dest/f).read_bytes()!=(ROOT/f).read_bytes():
                raise SystemExit('Different result: '+f)
            print('Matched',f)
        print('PASS two early omissions: 3 data files and 1 table')


if __name__=='__main__':
    main()
