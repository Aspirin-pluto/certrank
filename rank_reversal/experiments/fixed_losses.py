"""Compare two predetermined budgets with the same late-time release.
Outputs one row per actual reversal. Independently rescore at a strict mean
one-second margin using both full and minimum-total constrained searches.
"""
import csv,tempfile
from itertools import combinations
import numpy as np
import fold,min_total_dev,preset
from profiles import load,S,H,ROOT
from exchange_layers import run
from pathlib import Path

def scan(cols,sites,ell,mode,T,search):
    tab,branch,_=fold.scan_pair(cols,sites,ell,H,T,mode)
    for h in range(len(tab)-1,-1,-1):
        z=tab[h]
        if z[0]<=T:continue
        if z[2]>T or run((z[2],z[1],branch.get(h,[])),search)[0]>T:
            return len(tab)-1-h
    raise ValueError

def get(year,p_s,ell,bounded):
    p=p_s*S
    _,ids,w=load(year)
    n=len(w)
    late=(w>=ell)&(w<=H)
    a=(np.where(w<=p,w,2*p)).sum(axis=0)
    b=w.sum(axis=0)
    for i,j in combinations(range(len(ids)),2):
        ga,gb=int(a[j]-a[i]),int(b[i]-b[j])
        if min(abs(ga),abs(gb))<=n*S or ga*gb<=0:continue
        pair=(i,j) if ga>0 else (j,i)
        cols=tuple(w[:,k].tolist() for k in pair)
        sites=[(p,0,abs(ga),0),(H,0,abs(gb),1)]
        t=w[:,pair]
        m=int(late[:,pair].sum())
        idx=np.flatnonzero(late[:,pair].ravel())
        val=t.ravel()[idx]
        costs=np.where(val<=p,val,2*p)
        loss=np.stack((np.where(idx%2, costs-ell,2*p-costs),np.where(idx%2,H-val,val-ell)))
        room=np.array([abs(ga),abs(gb)])-n*S-1
        signs=int(np.sum(loss.sum(axis=1)<=room))
        if signs:continue
        reuse=m-max(len(preset.reuse(idx,loss,room,k)) for k in (0,1))
        block=m-max(len(preset.block(idx,loss,room,t,k)) for k in (0,1))
        exact=scan(cols,sites,ell,0,n*S,bounded)
        restricted=scan(cols,sites,ell,2,n*S,bounded)
        assert exact<=min(reuse,block,restricted)
        yield dict(year=year,n=n,i=i,j=j,p=p_s,ell=ell,m=m,exact=exact,least=restricted,reuse=reuse,block=block,best=min(reuse,block))

def main():
    dest=ROOT/'audit'
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp,(dest/'fixed_losses.csv').open('w',newline='') as f:
        fold.build(tmp)
        search=min_total_dev.build(tmp)
        writer=None
        for year in (2025,2026,20260,2021,2022,2023,2024):
            for ell in ([60*S+1,60*S+10000,300*S+1] if year>=2025 else [60*S+1]):
                for p in (1000,2500):
                    data=list(get(year,p,ell,search))
                    if not writer:
                        writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
                        writer.writeheader()
                    writer.writerows(data)
                    print(year,ell,p,len(data),'additional records, affected comparisons',
                          *[(k,sum(r[k]-r['exact'] for r in data),sum(r[k]>r['exact'] for r in data)) for k in ('least','best')],flush=True)
if __name__=='__main__':main()
