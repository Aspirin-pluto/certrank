"""H versus its left limit at a strict 1 s margin. Generic B&B, no quota bound.
Python -B experiments/endpoint_decision.py from the study directory.
20260 = the 340 rows of 2026 absent from all five earlier editions.
One iteration per pair, including non-reversals. Unit is a microsecond.
"""
from pathlib import Path
import os,sys,csv,subprocess,tempfile
from itertools import combinations
import numpy as np
from profiles import load,H,S,ROOT
sys.path.insert(0,str(ROOT/'par2'))
import par2_exact as ex
from tails import tails

def price(t,z,left):
    return np.where(t<=z-left,t,2*z)

def trial(w,i,j,cut):
    n=len(w)
    T=n*S
    assert (w!=H).all()
    end=int((w[:,i]-w[:,j]).sum())
    a,b=((i,j) if end>=0 else (j,i))
    m=int(np.sum((w[:,[a,b]]>cut)&(w[:,[a,b]]<=H)))
    row=dict(a=a,b=b,n=n,m=m,B=abs(end))
    t=w[:,[a,b]]
    low,up=ex.release(t,cut)
    sites=ex.knots(t,low,up)
    v=ex.curves(t,sites,'par2')
    curve=dict(zip([(s,0) for s in sites]+[(s,1) for s in sites[1:]],v[1]-v[0]))
    assert curve[H,1]==curve[H,0]==-abs(end)
    win={(int(z),l):int(g) for (z,l),g in curve.items() if g>T and z-l<H}
    row['early']=max(g for (z,l),g in curve.items() if z-l<H)
    row['reversal']=int(bool(win) and abs(end)>T)
    if not row['reversal']:return row
    index=np.flatnonzero((low<up).ravel())
    assert len(index)==m
    vals=t.ravel()[index]
    id_b=index%2
    pts=np.array(sorted(win),dtype=np.int64)
    z,l=pts.T
    obs=price(vals,z[:,None],l[:,None])
    x=np.where(id_b==1,obs-price(cut+1,z[:,None],l[:,None]),2*z[:,None]-obs)
    mat=np.column_stack(([win[tuple(pt)]-T-1 for pt in pts],x))
    row['early_public']=int((mat[:,0]>=x.sum(axis=1)).any())
    runs=[sorted((int(t[u,s]),2*u+s) for u in range(n) if cut<t[u,s]<=H) for s in (0,1)]
    for left,name in [(0,'H'),(1,'prev')]:
        y=np.where(id_b==1,(1+left)*H-vals,vals-(cut+1))
        bound=abs(end)-T-1
        row['public_'+name]=int(bound>=y.sum())
        h,which,meta=ex.solve(mat,np.array([[bound,*y]],dtype=np.int64),-1)
        assert which is not None
        # Recheck the returned list by evaluating the two adverse completions.
        hidden=index[which]
        given=np.setdiff1d(index,hidden)
        p=tuple(pts[meta[0]])
        ex.replay(low,up,t,p,(H,left),given,1)
        row['k_'+name]=m-h
        row['hiddenB_'+name]=int((hidden%2).sum())
        row['p_'+name],row['left_'+name]=map(int,p)
        # Independent prefix/suffix restriction on the same sites.
        options={**win,(H,left):-abs(end)}
        choices=[tails(s,options,runs[s],cut,H,T) for s in (0,1)]
        block,limits,*_=max(choices,key=lambda a:len(a[0]))
        ex.replay(low,up,t,*limits,sorted(set(index)-block),1)
        row['tails_'+name]=m-len(block)
        assert len(block)<=h
    row['delta']=row['k_prev']-row['k_H']
    assert 0<=row['delta']<=row['hiddenB_H']
    assert row['tails_prev']>=row['tails_H']
    return row

def main():
    dest=ROOT/'audit'
    dest.mkdir(exist_ok=True)
    fields='year i j c a b n m B early reversal early_public public_H k_H hiddenB_H p_H left_H tails_H public_prev k_prev hiddenB_prev p_prev left_prev tails_prev delta'.split()
    with tempfile.TemporaryDirectory() as tmp,(dest/'endpoint.csv').open('w',newline='') as f:
        lib=Path(tmp)/'search.so'
        subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O3','-shared','-fPIC',str(ROOT/'par2/par2_search.cpp'),'-o',str(lib)],check=True)
        ex.init(lib)
        out=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
        out.writeheader()
        for c in (60,300):
            for year in [2025,2026,20260]+([] if c==300 else [2021,2022,2023,2024]):
                _,names,w=load(year)
                assert (w!=H).all()
                rev=[]
                for i,j in combinations(range(len(names)),2):
                    r=dict(year=year,i=i,j=j,c=c,**trial(w,i,j,c*S))
                    out.writerow(r)
                    if r['reversal']:rev.append(r)
                f.flush()
                for tag,group in [('all',rev),('joint',[d for d in rev if not d['early_public'] and not d['public_H']])]:
                    print(year,c,tag,len(group),'changed',sum(d['delta']>0 for d in group),'cost H versus prev',sum(d['k_H'] for d in group),sum(d['k_prev'] for d in group),'max',max((d['delta'] for d in group),default=0),'tails misses H prev',*[sum(d['k_'+k]!=d['tails_'+k] for d in group) for k in ['H','prev']],flush=True)
    print('PASS all endpoints, returned lists and Tails directly replayed')
if __name__=='__main__':main()
