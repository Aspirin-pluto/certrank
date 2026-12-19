"""Verify every LP switch independently by minimising weighted hidden losses. Run in lp/ with python -B check.py."""
import sys,csv,os
from pathlib import Path
from functools import lru_cache
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'experiments'))
from profiles import load
tables={year:load(year)[2] for year in (2025,2026)}
L=60*10**6+1
H=5000*10**6
A=30*10**6
@lru_cache(maxsize=1)
def build(key):
    year,i,j=key
    # Direct PAR-2 at all events and all admissible left limits.
    t=tables[year][:,[i,j]].ravel()
    events=sorted(set([A,L,H]+[int(s) for s in t if A<=s<=H]))
    clock=np.repeat(events,2)[1:,None]
    cutoff=clock-(np.arange(len(clock))%2)[:,None]
    price=np.where(t<=cutoff,t,2*clock)
    g=price[:,1::2].sum(1)-price[:,::2].sum(1)
    ids=np.flatnonzero((t>=L)&(t<=H))
    minimum=np.where(L<=cutoff,L,2*clock)
    maximum=np.where(H<=cutoff,H,2*clock)
    penalties=price[:,ids]
    mats=[np.where(ids%2==s,maximum-penalties,penalties-minimum) for s in (0,1)]
    assert all(np.min(m)>=0 for m in mats)
    return len(ids),g,mats,[np.sort(v,axis=1).cumsum(axis=1) for v in mats]
def feasible(x,y,u,v,h):
    # The projection of fractionally hiding h runs is the convex
    # hull of cost pairs for h-element sets. Optimise nonnegative
    # linear forms exactly, starting from the two axis minimisers.
    pairs=None
    def best(r,s):
        nonlocal pairs
        if (r+s)*10**10<2**63:
            take=np.argpartition(r*x+s*y,h-1)[:h]
            return int(x[take].sum()),int(y[take].sum())
        if pairs is None:pairs=list(zip(x.tolist(),y.tolist()))
        chosen=sorted(pairs,key=lambda p:r*p[0]+s*p[1])[:h]
        return sum(a for a,b in chosen),sum(b for a,b in chosen)
    a,b=best(1,0)
    if a>u:return False
    if b<=v:return True
    c,d=best(0,1)
    if d>v:return False
    if c<=u:return True
    while True:
        # Segment across x=u. Either it meets the target rectangle,
        # or its supporting direction finds a lower-cost point or excludes it.
        r,s=b-d,c-a
        assert r>0 and s>0 and a<=u<c and d<=v<b
        if r*a+s*b<=r*u+s*v:return True
        xx,yy=best(r,s)
        if r*xx+s*yy>r*u+s*v:return False
        if xx<=u and yy<=v:return True
        if xx>u:c,d=xx,yy
        else:a,b=xx,yy
@lru_cache(None)
def permits(key,eta,k):
    m,g,(X,Y),(SX,SY)=build(key)
    h=m-k
    assert 0<h<m
    P=np.flatnonzero(SX[:,h-1]<=g-eta-1)
    Q=np.flatnonzero(SY[:,h-1]<=-g-eta-1)
    if not len(P) or not len(Q):return False
    # Jointly prune rectangles. Each component minimum underestimates
    # the loss everywhere, the maximum lead enlarges the allowance.
    @lru_cache(None)
    def relax(side,a,b):
        ids=(P,Q)[side][a:b]
        return (X,Y)[side][ids].min(axis=0),int(((1-2*side)*g[ids]).max())-eta-1
    cells=[(0,len(P),0,len(Q))]
    while cells:
        a,b,c,d=cells.pop()
        x,u=relax(0,a,b);y,v=relax(1,c,d)
        if np.partition(x+y,h-1)[:h].sum()>u+v:continue
        if not feasible(x,y,u,v,h):continue
        if b-a==d-c==1:return True
        if b-a<d-c:
            z=(c+d)//2
            cells.extend(((a,b,z,d),(a,b,c,z)))
        else:
            z=(a+b)//2
            cells.extend(((z,b,c,d),(a,z,c,d)))
    return False
def test(row):
    y,i,j,l,u,I,b=map(int,row.values());key=y,i,j
    if l<b:assert permits(key,b-1,I-1),row
    if b<u:assert not permits(key,b,I-1),row
    return int(l<b)+int(b<u)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(int(os.getenv("LP_WORKERS","4"))) as pool:
        for name in ['breaks']:
            rows=list(csv.DictReader(open(Path(__file__).resolve().parent/(name+'.csv'))))
            size=len(rows)
            checks=sum(pool.map(test,rows,chunksize=15))
            print('PASS direct test of',checks,'split-side values on',size,'rows',flush=True)
    for eta in (2360000000,2400000000):
        assert permits((2026,9,10),eta,288)
        assert not permits((2026,9,10),eta,286)
        v=287 if permits((2026,9,10),eta,287) else 288
        assert v==(287 if eta==2360000000 else 288)
        print('2026 (9,10)',eta/(400*10**6),'seconds: ceil LP =',v)
