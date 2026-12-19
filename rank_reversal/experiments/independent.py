"""Standalone replay for joint_400_0_0.0; no production imports."""
from pathlib import Path
import csv
from decimal import Decimal
from itertools import combinations
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
RES=ROOT/'results'
S=1000000
H=5000*S

def panel(year):
    file={2022:'main-seq.csv',2023:'results_main_detailed.csv',2024:'detailed_main.csv'}[year]
    with (ROOT/'data'/'raw'/f'sc{year}'/file).open(encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(f); labels=next(rows); data=[r for r in rows if r]
    cols=[i for i,v in enumerate(labels) if i and v not in 'benchmark verified-result claimed-result vresult aresult result'.split()]
    assert len(data)==len({r[0] for r in data})==400 and len(cols)=={2022:50,2023:42,2024:14}[year]
    def ticks(v):
        t=Decimal(v)*S
        assert t==int(t) and (0<t<=H or t==2*H)
        return min(int(t),H)
    truth=np.array([[ticks(r[i]) for i in cols] for r in data],dtype=np.int64)
    tiers=np.random.default_rng(year).integers(0,4,size=truth.shape)
    cap=np.array([10,60,600,3600],dtype=np.int64)[tiers]*S
    return [labels[i] for i in cols],truth,cap

def sides(t,c,a,h,witness,k):
    low=np.minimum(t,c); high=np.where(c<t,h,t); ids=np.flatnonzero(c<t)
    assert len(witness)==len(set(witness))==k and set(witness)<=set(ids)
    # Direct post-reveal envelopes: no use of the loss arrays below.
    l=low.copy(); u=high.copy(); l[witness]=t[witness];u[witness]=t[witness]
    grid=np.unique(np.r_[a,h,l,u]);grid=grid[grid>=a,None]
    def margin(j):
        return np.minimum(grid,l[j::2]).sum(1)-np.minimum(grid,u[1-j::2]).sum(1)
    proof=[]
    for j in [1,0]:
        d=margin(j); b=d.argmax();proof.extend((int(grid[b,0]),int(d[b])))
    # All unknown costs are nondecreasing in time. Keep strict positive records only.
    g=np.unique(np.r_[a,h,low,high,t]);g=g[g>=a]
    def capped(z):
        vals,cnt=np.unique(z,return_counts=True)
        ii=np.searchsorted(vals,g)
        return np.r_[0,np.cumsum(vals*cnt)][ii]+g*(len(z)-np.r_[0,np.cumsum(cnt)][ii])
    diff=capped(t[1::2])-capped(t[::2]);q=len(ids)-k+1
    def one(d,j):
        keep=d>np.maximum.accumulate(np.r_[0,d[:-1]])
        v=g[keep,None]; slack=d[keep]-1
        z=np.minimum(v,t[ids]); cost=np.where(ids%2==j,z-np.minimum(v,low[ids]),v-z)
        if q>len(ids):return np.empty((0,len(ids)+1),dtype=np.int64)
        ok=np.partition(cost,q-1,axis=1)[:,:q].sum(1)<=slack
        return np.column_stack((slack[ok],cost[ok]))
    return proof,len(ids),q,one(diff,1),one(-diff,0)

def pack(m,q,x,y):
    return m, q, x, y

def real():
    panels={year:panel(year) for year in (2022,2023,2024)}
    with (RES/'long/joint_400_0_0.0.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    def key(r):return tuple(int(r[z]) for z in ('year','i','j'))
    assert len(rows)==len(set(map(key,rows)))==909
    for r in rows:
        y,i,j=key(r);names,t,c=panels[y];k=int(r['optimum'])
        assert names[i]==r['A'] and names[j]==r['B'] and k==int(r['upper']) and r['status']=='exact'
        assert (r['n'],r['seed'],r['eps'])==('400','0','0.0')
        ids=list(map(int,r['witness'].split()))
        proof,m,q,x,z=sides(t[:,[i,j]].ravel(),c[:,[i,j]].ravel(),30*S,H,ids,k)
        assert m==int(r['m']) and proof[1]>0 and proof[3]>0,(key(r),proof)
        yield dict(year=y,i=i,j=j,k=k,L_at_us=proof[0],L_sum_us=proof[1],negU_at_us=proof[2],negU_sum_us=proof[3],q=q,nL=len(x),nU=len(z)),pack(m,q,x,z)
