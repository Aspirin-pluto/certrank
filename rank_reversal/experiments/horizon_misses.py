"""Why Tails misses the one-second optimum with the final win fixed.

For each miss, maximise omissions on either solver alone. Also test every
contiguous block of an optimal cardinality in each sorted list. Record a
separate lower bound using only the sum of the two losses at each site.
"""
import csv
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from anchor_reference import ROOT, H, exact, load

def key(r):
    return tuple(int(r[c]) for c in ('year','i','j'))

def check(entry, names, scores, witness):
    year,i,j=key(entry)
    a,b,m,opt,kt=(int(entry[k]) for k in ('A','B','m','exact','tails'))
    w=scores[:,[a,b]]
    _,_,_,indices,(x,sites,_),(y,ysites,_)=exact.prepare(
        (year,a,b,names[a],names[b],1,60,w))
    y=y[np.all(ysites==(H,False),axis=1)]
    assert len(y)==1 and m==len(indices)
    h=m-opt
    assert exact.solve(x,y,-1)[0]==h
    def minimum_excess(k,ids):
        # A positive minimum excludes k omissions at every allowed pair.
        sums=np.sort(x[:,1:][:,ids]+y[:,1:][:,ids],axis=1)[:,:k].sum(axis=1)
        return int((sums-x[:,0]-y[0,0]).min()) if len(ids)>=k else None
    single=[]
    summed=[]
    block=False
    for s in (0,1):
        ids=np.flatnonzero(indices%2==s)
        ids=ids[np.argsort(w.ravel()[indices[ids]],kind='stable')]
        selected=np.r_[0,ids+1]
        hidden=exact.solve(x[:,selected],y[:,selected],-1)[0]
        single.append(m-hidden)
        summed.append(minimum_excess(h,ids))
        if len(ids)>=h:
            def feasible(z):
                prefix=np.column_stack((np.zeros(len(z),dtype=np.int64),
                                       np.cumsum(z[:,ids+1],axis=1)))
                return (prefix[:,h:]-prefix[:,:-h]<=z[:,0,None]).any(axis=0)
            block|=bool((feasible(x)&feasible(y)).any())
    assert opt<=min(single)<=kt and (not block or opt==min(single))
    why='mixed' if opt<min(single) else 'shifted' if block else 'noncontiguous'
    all_excess=minimum_excess(h+1,np.arange(m))
    hidden=set(map(int,indices))-set(witness['peak']['disclosed'])
    by_solver=[sum(t%2==s for t in hidden) for s in range(2)]
    if (year,i,j)==(2026,9,10):
        assert len(x)==10 and h==15 and kt==293 and min(summed)>0 and all_excess>0
        assert by_solver==[8,7] and len(hidden)==15
        assert witness['peak']['positive']['event_us']==3519110000
        assert witness['peak']['positive']['left'] and witness['peak']['negative']['event_us']==H
    return (year,i,j,a,b,len(x),m,opt,kt,*single,why,all_excess,*summed,*by_solver)

def main():
    if not __debug__:
        raise SystemExit('Use Python assertions.')
    with (ROOT/'results/anchor_reference.csv').open(newline='') as f:
        misses=[r for r in csv.DictReader(f) if r['public_early']==r['public_final']=='0'
                and r['exact']!=r['tails']]
    with (ROOT/'results/anchor_reference.jsonl').open() as f:
        witness={key(r):r for r in map(json.loads,f)}
    with TemporaryDirectory() as tmp:
        lib=Path(tmp)/'search.so'
        subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-shared','-fPIC',
                        str(ROOT/'par2/par2_search.cpp'),'-o',str(lib)],check=True)
        exact.init(lib)
        tables={year:load(year)[1:] for year in (2025,2026)}
        results=[check(r,*tables[key(r)[0]],witness[key(r)]) for r in misses]
    assert len(results)==8
    with (ROOT/'results/horizon_misses.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(('year i j A B sites m opt tails only_A only_B reason excess_h_plus_one '
                         'excess_h_A excess_h_B peak_hidden_A peak_hidden_B').split())
        writer.writerows(results)
    for r in results:
        print(*r)
if __name__=='__main__':
    main()
