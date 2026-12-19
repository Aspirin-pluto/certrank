"""Frozen-protocol reference search on the 2025/26 published runtime profiles.

From the supplement root run python -B experiments/heldout_exact.py --workers 2.
No predictions, heuristic incumbents or count bounds enter the exact Free search.
As in par2/par2_exact.py, Peak provides its initial feasible solution. Separate
is solved with the clipped continuous domain when both wins need evidence.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import combinations
import json
import os
import numpy as np
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'par2'))
import par2_exact as ex
import continuous
from check_witnesses import C, H, S, T, DEN, sweep
from profiles import load
import window_round
from tails import tails

def eligible():
    for year in (2025, 2026):
        _,names,w=load(year)
        assert w.shape==(400,len(names))
        for i,j in combinations(range(len(names)),2):
            t=w[:,[i,j]]
            curve=sweep(*t.T.tolist())
            if max(curve.values())>T and min(curve.values()) < -T:
                yield year,i,j,names[i],names[j],1,60,t

def filtered():
    """The separate 340-row sensitivity study. Its threshold is 340 seconds."""
    ids,names,w=load(20260)
    assert w.shape==(340,len(names))
    for i,j in combinations(range(len(names)),2):
        t=w[:,[i,j]]
        curve=sweep(*t.T.tolist())
        if min(max(curve.values()),-min(curve.values()))>len(ids)*S:
            yield i,j,t

def filtered_free(z):
    """Free search independent of coarse counts; no one-sided heuristics."""
    ex.lib=plain
    i,j,t=z
    lo,hi=ex.release(t,C)
    curve=sweep(*t.T.tolist())
    ids=np.flatnonzero((lo<hi).ravel())
    threshold=len(t)*S
    def side(s):
        sites=sorted((p for p in curve if (1-2*s)*curve[p]>threshold),
                     key=lambda p:(p[0],-p[1]))
        budget=np.array([p[0] for p in sites],dtype=np.int64)[:,None]
        cutoff=budget-np.array([p[1] for p in sites],dtype=np.int64)[:,None]
        def price(table):
            ticks=table.ravel()[ids][None,:]
            return np.where(ticks<=cutoff,ticks,2*budget)
        real=price(t)
        losses=np.where(ids%2==s,price(hi)-real,real-price(lo))
        room=np.array([(1-2*s)*curve[p]-threshold-1 for p in sites])
        assert (losses>=0).all()
        matrix=np.column_stack((room,losses))
        public=bool((losses.sum(1)<=room).any())
        assert public==(max(sweep(hi[:,s].tolist(),lo[:,1-s].tolist()).values())>threshold)
        return sites,matrix,public
    ps,x,a=side(0)
    qs,y,b=side(1)
    n,hidden,meta=ex.solve(x,y,-1)
    assert hidden is not None and ex.solve(x[::-1],y[::-1],n)[0]==n
    disclosed=np.delete(ids,hidden).tolist()
    p,q=ps[meta[0]],qs[meta[1]]
    cert=ex.replay(lo,hi,t,p,q,disclosed,1)
    row=dict(year=20260,i=i,j=j,m=len(ids),initial_signs=int(a)+int(b),free=len(disclosed))
    return dict(**row,positive=cert[0],negative=cert[1],disclosed=disclosed)

def compare(z):
    year,i,j,_,_,eps,checkpoint,t=z
    assert eps==1 and checkpoint==60 and C==60*S and T==400*S and DEN==801
    # The two compilations use the original and scaled clipping weights.
    ex.lib=plain
    row,rec,_=ex.test(z)
    opt=row['free']
    key=year,i,j
    cols=t.T.tolist()
    curve=sweep(*cols)
    low,high=ex.release(t,C)
    gains=window_round.run((*key,t))
    assert gains[:5]==[*key,row['m'],2-row['initial_signs']]
    row.update(kp=gains[5],kq=gains[6])
    for k,rule in enumerate(('union','reuse','round')):
        p,q,ds=gains[12+3*k:15+3*k]
        disclosed=list(map(int,ds.split()))
        row[rule]=gains[7+k]
        assert len(disclosed)==row[rule]>=opt
        rec[rule]=dict(p801=p,q801=q,disclosed=disclosed)
    assert opt<=row['round']<=opt+1
    late=[sorted((u,2*r+s) for r,u in enumerate(col) if C<u<=H)
          for s,col in enumerate(cols)]
    masked={idx for seq in late for _,idx in seq}
    runs=[tails(s,curve,late[s],C,H,T) for s in (0,1)]
    hidden,sites,_,_=max(runs,key=lambda z:len(z[0]))
    disclosed=sorted(masked-hidden)
    ex.replay(low,high,t,*sites,disclosed,eps)
    p,q=[u*DEN-left for u,left in sites]
    row['tails']=len(disclosed)
    rec['tails']=dict(p801=p,q801=q,disclosed=disclosed)
    assert opt<=row['tails']
    if row['initial_signs']==0:
        ex.lib=clipped
        sep=continuous.run(z)
        assert (row['kp'],row['kq'])==(sep['kp'],sep['kq'])
        row['separate']=sep['k']
        rec['separate']=sep
        assert opt<=row['separate']<=row['union']
    else:
        # The zero-cost win is already forced. Every optimal Free list must
        # attain the single positive one-sided minimum (if there is one).
        assert opt==max(row['kp'],row['kq'])==row['union']==row['reuse']
        row['separate']=opt
        rec['separate']=dict(same_as='free')
    return row,rec

def init(file1,file2):
    global plain,clipped
    ex.init(file1)
    plain=ex.lib
    ex.init(file2)
    clipped=ex.lib

def run(workers,out):
    jobs=list(eligible())
    print('Strict reversals',dict(Counter(z[0] for z in jobs)),flush=True)
    with TemporaryDirectory() as tmp:
        src=ROOT/'par2/par2_search.cpp'
        original=src.read_text()
        assert original.count('I(1) << 22')==1
        second=Path(tmp)/'scaled.cpp'
        second.write_text(original.replace('I(1) << 22','I(1) << 18'))
        libs=[]
        for name in (src,second):
            dest=Path(tmp)/(name.stem+'.so')
            subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-shared',
                            '-fPIC',str(name),'-o',str(dest)],check=True)
            libs.append(str(dest))
        with ProcessPoolExecutor(workers,initializer=init,initargs=tuple(libs)) as pool:
            rows,records=zip(*pool.map(compare,jobs))
            sub=list(pool.map(filtered_free,filtered()))
    out.mkdir(exist_ok=True,parents=True)
    with (out/'heldout_exact.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0])
        wr.writeheader()
        wr.writerows(rows)
    with (out/'heldout_witnesses.jsonl').open('w') as f:
        for rec in records:
            print(json.dumps(rec,separators=(',',':')),file=f)
    with (out/'heldout_filtered.jsonl').open('w') as f:
        for rec in sub:
            print(json.dumps(rec,separators=(',',':')),file=f)
    print('2026 filtered',len(sub),'initial signs',dict(Counter(r['initial_signs'] for r in sub)),
          'joint Free',sum(r['free'] for r in sub if r['initial_signs']==0))
    for year in (2025,2026):
        group=[r for r in rows if r['year']==year]
        print(year,'initial signs',dict(Counter(r['initial_signs'] for r in group)))
        for label,batch in [('all',group),('joint',[r for r in group if r['initial_signs']==0])]:
            print(label,len(batch),{k:sum(r[k] for r in batch)
                for k in 'm peak separate union reuse tails round free'.split()})
    print('PASS later years, strict wins, exact reversal exclusions and baseline comparisons')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable Python assertions')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workers',type=int,default=2)
    ap.add_argument('--out',type=Path,default=ROOT/'results')
    opts=ap.parse_args()
    run(opts.workers,opts.out)
