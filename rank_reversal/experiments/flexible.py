"""Allow two blocks anywhere, retaining one-per-side placements on ties.
Also try steepest ascent on single swaps from this improved incumbent.
"""
import csv,os,ctypes as ct,subprocess,tempfile
from pathlib import Path
from itertools import groupby
import numpy as np
from local_records import data
from swap_budget import costs,improve
from profiles import ROOT,S,H,load
def lib(tmp):
    so=Path(tmp)/'same.so'
    subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O3','-fPIC','-shared',str(Path(__file__).with_name('same_side.cpp')),'-o',str(so)],check=True)
    f=ct.CDLL(str(so)).same
    t,i,v=ct.c_int64,ct.c_int,np.ctypeslib.ndpointer(dtype=np.int64,flags='C_CONTIGUOUS')
    f.restype=t; f.argtypes=[i,v,v,t,t,i,t,v]
    return f
def replay(ff,records):
    k0=lambda r:tuple(r[c] for c in ('year','i','j','p'))
    previous=None
    for (y,i,j,p),g in groupby(data(),k0):
        if y!=previous:
            w=load(y)[2];previous=y
        first=i if np.where(w[:,i]<=p*S,w[:,i],2*p*S).sum()<np.where(w[:,j]<=p*S,w[:,j],2*p*S).sum() else j
        t=w[:,[first,i+j-first]]
        ids,leads,loss=costs(t,p*S)
        orders=[]
        for s in [0,1]:
            indices=np.flatnonzero(ids%2==s)
            orders.append(indices[np.argsort(t.ravel()[ids[indices]],kind='stable')])
        for r in g:
            h=r['h']; a=next(records)
            assert k0(a)==k0(r) and h==a['h']
            pick=np.zeros(len(ids),bool)
            for s in [0,1]:
                off=a['AB'[s]+'_start']
                pick[orders[s][off:off+a['AB'[s]+'_count']]]=True
            best=r['blocks']
            for s,o in enumerate([orders[0],orders[1][::-1]]):
                wins=np.zeros(4,dtype=np.int64)
                x,z=loss[:,o].copy()
                assert (np.diff(x)<=0).all() and (np.diff(z)>=0).all()
                val=ff(len(o),x,z,*leads,h,best,wins)
                if val>best:
                    u,b,v,c=wins
                    pick[:]=False
                    pick[o[u:u+b]]=True;pick[o[v:v+c]]=True;best=val
            assert pick.sum()==h and best==min(leads-loss[:,pick].sum(axis=1))
            new,final,trace=improve(ids,leads,loss,pick)
            assert new.sum()==h and best<=min(final)<=r['exact']
            assert best!=r['blocks'] or a['swap']==min(final)
            fmt=lambda m:' '.join(map(str,ids[m]))
            yield [y,i,j,p,h,best,min(final),len(trace),fmt(pick),fmt(new)]
def main():
    with tempfile.TemporaryDirectory() as tmp,(ROOT/'audit'/'flexible.csv').open('w',newline='') as target,(ROOT/'audit/local_records.csv').open() as src:
        ff=lib(tmp)
        records=({k:int(v) for k,v in r.items()} for r in csv.DictReader(src))
        w=csv.writer(target,lineterminator='\n')
        w.writerow('year i j p h two local steps two_ids local_ids'.split())
        for k,z in enumerate(replay(ff,records)):
            w.writerow(z)
            if k==1767:target.flush()
        print(k+1,'checked')
if __name__=='__main__':main()
