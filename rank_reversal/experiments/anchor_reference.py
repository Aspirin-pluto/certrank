"""Independent anchored PAR-2 verification at a 1 s margin, 60 s checkpoint.

Run python -B experiments/anchor_reference.py from the experiment root.
No count bound, quota or exchange path is used. All comparison IDs retain the
original solver order. Record 2*r identifies the earlier winner's r-th run,
2*r+1 the winner's at the horizon. Budget numerators use 1/801 microsecond.
The matched comparison reads heldout_exact.csv after the independent search.
Peak fixes the horizon and restricts the early win to any tied maximum lead.
Positions at H are raw PAR-2 ordering of the included columns, not awards.
"""
import argparse
from collections import Counter
import csv
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'par2'))
from check_witnesses import C, H, S, T, DEN, sweep
import par2_exact as exact
from profiles import load
from tails import tails

def check_pair(year, i, j, names, w):
    gap = int((w[:, j] - w[:, i]).sum())
    if abs(gap) <= T:
        return None
    # A wins earlier and B wins at H. Do not use the event H to test A.
    A, B = (i,j) if gap < 0 else (j,i)
    t = w[:,[A,B]]
    columns = t.T.tolist()
    curve = sweep(*columns)
    late = (H,False)
    assert curve[late] == -abs(gap)
    if max(curve.values()) <= T:
        return None
    curve = {s:v for s,v in curve.items() if v > T or s == late}
    lo,hi,_,indices,(x,xsites,_),(y,ysites,_) = exact.prepare(
        (year,A,B,names[A],names[B],1,60,t))
    fixed = np.all(ysites == late,axis=1)
    assert fixed.sum() == 1
    y=y[fixed]
    m=len(indices)
    assert {tuple(s):int(room)+T+1 for s,room in zip(xsites,x[:,0])} == {
        s:v for s,v in curve.items() if s!=late}
    assert y[0,0]+T+1==abs(gap)
    public_a = max(sweep(hi[:,0].tolist(),lo[:,1].tolist()).values()) > T
    public_b = int((lo[:,0]-hi[:,1]).sum()) > T
    assert int(public_a)==int(np.any(x[:,1:].sum(axis=1)<=x[:,0]))
    assert int(public_b)==int(y[0,1:].sum()<=y[0,0])
    result=dict(year=year,i=i,j=j,A=A,B=B,m=m,public_early=int(public_a),public_final=int(public_b))
    def search(matrix, sites):
        h,hidden,meta = exact.solve(matrix,y,-1)
        assert hidden is not None
        if h<m:
            assert exact.solve(matrix[::-1],y,h)[0]==h
        shown = np.delete(indices,hidden).tolist()
        p = sites[meta[0]]
        a,b = exact.replay(lo,hi,t,p,late,shown,1)
        assert a['budget_num'] < b['budget_num'] == H*DEN
        return dict(k=m-h,positive=a,negative=b,disclosed=shown)
    reference = search(x,xsites)
    peaks=x[:,0]==x[:,0].max()
    peak = search(x[peaks],xsites[peaks])
    runs = [sorted((v,2*r+s) for r,v in enumerate(col) if C<v<=H) for s,col in enumerate(columns)]
    variants = [tails(s,curve,runs[s],C,H,T) for s in [0,1]]
    hidden,sites,_,_ = max(variants,key=lambda z:len(z[0]))
    assert sites[1] == late
    shown=sorted(set(indices.tolist())-hidden)
    a,b=exact.replay(lo,hi,t,*sites,shown,1)
    assert reference['k'] <= min(peak['k'],len(shown))
    result.update(peak=peak['k'],tails=len(shown),exact=reference['k'])
    witness = dict(year=year,i=i,j=j,A=A,B=B,exact=reference,peak=peak,
                   tails=dict(k=len(shown),positive=a,negative=b,disclosed=shown))
    return result,witness

def write_csv(path,rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def run(out):
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    assert (C,H,T,DEN)==(60*S,5000*S,400*S,801)
    out.mkdir(exist_ok=True,parents=True)
    rows=[]; witnesses=[]; order=[]
    with TemporaryDirectory() as tmp:
        lib=Path(tmp)/'par2_search.so'
        subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-shared','-fPIC',
                        str(ROOT/'par2'/'par2_search.cpp'),'-o',str(lib)],check=True)
        exact.init(lib)
        for year in (2025,2026):
            _,names,w=load(year)
            assert w.shape==(400,len(names))
            means=w.sum(axis=0)
            for rank,j in enumerate(sorted(range(len(names)),key=means.__getitem__),1):
                order.append(dict(year=year,position=rank,index=j,solver=names[j],total_par2_us=int(means[j])))
            for i,j in combinations(range(len(names)),2):
                z=check_pair(year,i,j,names,w)
                if z is None: continue
                row,witness=z
                rows.append(row);witnesses.append(witness)
            group=[r for r in rows if r['year']==year]
            print(year,'reversals',len(group),'public (early, final)',dict(Counter(
                (r['public_early'],r['public_final']) for r in group)))
            for label,sub in [('all',group),('joint',[r for r in group if not r['public_early'] and not r['public_final']])]:
                print(label,len(sub),{k:sum(r[k] for r in sub) for k in ('m','peak','tails','exact')},
                    'Tails optima',sum(r['tails']==r['exact'] for r in sub),
                    'peak improved',sum(r['peak']>r['exact'] for r in sub))
    # Join on IDs, since the two unrestricted groups and the anchored groups
    # do not in general select the same pairs or have the same cardinality.
    def key(r):
        return tuple(int(r[k]) for k in ('year','i','j'))
    source=out/'heldout_exact.csv'
    if not source.exists():
        source=ROOT/'results/heldout_exact.csv'
    with source.open() as f:
        free={key(r):r for r in csv.DictReader(f)}
    matched=[]
    for r in rows:
        other=free[key(r)]
        assert r['m']==int(other['m'])
        assert r['exact']>=int(other['free'])
        matched.append({**r,'free':int(other['free']),
                        'free_public':int(other['initial_signs'])})
    print('Unrestricted reversals without an anchored reversal',
          sorted(set(free)-{key(r) for r in matched}))
    print('Matched reversals',len(matched),'total anchored',sum(r['exact'] for r in matched),
          'total unrestricted',sum(r['free'] for r in matched),
          'strict increases',sum(r['exact']>r['free'] for r in matched))
    write_csv(out/'anchor_reference.csv',matched)
    write_csv(out/'anchor_order.csv',order)
    with (out/'anchor_reference.jsonl').open('w') as f:
        for q in witnesses: print(json.dumps(q,separators=(',',':')),file=f)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=ROOT/'results')
    run(ap.parse_args().out)
