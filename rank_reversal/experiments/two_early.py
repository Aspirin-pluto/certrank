"""Compute the two-early-solve test directly from the 2025/26 score archives.

The calculation does not read archived thresholds or exact optima.
Use --csv to save the per-size profile. The second script score_two.py
performs the separate comparison against the reference data.
"""
from pathlib import Path
import argparse
import csv
import ctypes as ct
import os
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from profiles import ROOT, S, H, cases
from anchored import domain
from domain import Domain
from check_witnesses import sweep

ELL=60*S+1


def build(tmp):
    src=Path(__file__).with_suffix('.cpp')
    so=Path(tmp)/'two_early.so'
    subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-fPIC',
                    '-shared',str(src),'-o',str(so)],check=True)
    return so


def init(so):
    global solver
    solver=ct.CDLL(str(so)).two_early
    arr=np.ctypeslib.ndpointer(dtype=np.int64,flags='C_CONTIGUOUS')
    i,t=ct.c_int,ct.c_int64
    solver.argtypes=[i,arr,i,arr,t,t,t,arr]
    solver.restype=None


def scan(cols, sites, ell, horizon, floor):
    data=np.asarray([(v,k) for k,col in enumerate(cols)
                     for v in col if ell<=v<=horizon],dtype=np.int64)
    m=len(data)
    out=np.full((m+1,4),floor,dtype=np.int64)
    solver(m,data,len(sites),np.asarray(sites,dtype=np.int64),ell,horizon,floor,out)
    assert np.all(out[:,1:]<=out[:,0,None])
    assert np.all(out[:-1,:2]>=out[1:,:2])
    return out.tolist()


def evaluate(job):
    key,_,cols=job
    rows=[]
    b,R,F,_,_,sites=domain(cols)
    for mode in ('Horizon','Free'):
        if mode=='Horizon':
            data=cols[1-b],cols[b]
        else:
            both=Domain(cols)
            F,R=max(both.signs(ELL-1)),both.R
            sites=sorted(((z,int(l),abs(g),int(g<0)) for (z,l),g in sweep(*cols).items()
                          if abs(g)>F),key=lambda s:(s[0],-s[1]))
            data=cols
        if R<=F:continue
        results=scan(data,sites,ELL,H,F)
        assert results[0][:2]==[R,R]
        for h,(c,q,u,raw) in enumerate(results):
            if c>F:rows.append((mode,*key,h,c,q,u,raw))
    return rows


def main():
    if not __debug__:raise SystemExit('Keep Python assertions enabled.')
    opts=argparse.ArgumentParser(description=__doc__)
    opts.add_argument('--workers',type=int,default=4)
    opts.add_argument('--csv',type=Path,default=ROOT/'results/two_early.csv')
    args=opts.parse_args()
    totals=dict(Horizon=0,Free=0)
    with tempfile.TemporaryDirectory() as tmp, args.csv.open('w',newline='') as stream:
        so=build(tmp)
        w=csv.writer(stream,lineterminator='\n')
        w.writerow('mode year i j h count two exceptional raw'.split())
        with ProcessPoolExecutor(args.workers,initializer=init,initargs=(so,)) as pool:
            for rows in pool.map(evaluate,cases([2025,2026])):
                for row in rows:
                    if row[4]==0:totals[row[0]]+=1
                w.writerows(rows)
    assert totals==dict(Horizon=108,Free=102)
    print('PASS profiles from full scores',totals)


if __name__=='__main__':
    main()
