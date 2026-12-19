"""Free-window PAR-2. Integer search for a certificate within one of optimal.
Full data are consulted by the curator. A reader verifies the chosen records.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import csv, argparse, time
import numpy as np
import metric_alignment as m
from reuse import prefix
from add_one import cover
S,H,ROOT=m.S,m.H,m.ROOT
C=60*S
E=400*S

def cases():
    for year in m.YEARS:
        _,names,w=m.load_year(year)
        pts=m.budget_points(w)
        scores=np.hstack([m.score_curves(w,pts,'par2'),m.score_curves(w,pts[1:],'par2','left')])
        for i,j in combinations(range(len(names)),2):
            d=scores[j]-scores[i]
            if d.max()>E and d.min() < -E:
                yield year,i,j,w[:,[i,j]].copy()

def problem(t):
    masked=(t>C)&(t<=H)
    ids=np.flatnonzero(masked.ravel())
    lo=np.where(masked,C+1,t)
    hi=np.where(masked,H,t)
    events=np.unique(np.r_[m.START,H,t.ravel(),C+1])
    events=events[(events>=m.START)&(events<=H)]
    h=np.repeat(events,2)[1:];left=(np.arange(len(h))%2)==1
    def scores(z):
        full=m.score_curves(z,events,'par2').T
        prior=m.score_curves(z,events,'par2','left').T
        return np.stack([prior,full],axis=1).reshape(-1,2)[1:]
    actual,fast,slow=map(scores,(t,lo,hi))
    def side(a):
        g=actual[:,1-a]-actual[:,a]
        ix=np.flatnonzero(g>E)
        base=fast[ix,1-a]-slow[ix,a]-E
        at=h[ix,None]
        def cost(v):return np.where(v<=at-left[ix,None],v,2*at)
        truth=cost(t.ravel()[ids])
        gains=np.where(ids%2==a,cost(H)-truth,truth-cost(C+1))
        assert (gains>=0).all() and np.array_equal(gains.sum(1)+base,g[ix]-E)
        return base,gains,g[ix]-E,ix
    return ids,h,left,side(0),side(1)

def rectangle_round(x,marg,y,neg,z,lower):
    # Each range contributes the minimum of each loss and maximum of the margin.
    # Nonnegative weighted tests prune without requiring monotone losses in h.
    def relax(g,d,start,end,cache):
        key=start,end
        if key not in cache:
            w=g[start:end].min(axis=0)
            cache[key]=(w,int(w.sum()-d[start:end].max())+1)
        return cache[key]
    A,B={},{}
    stack=[(0,len(marg),0,len(neg))]
    visited=0
    while stack and len(z)>lower+1:
        a,b,i,j=stack.pop()
        k=len(z)-2
        u,r=relax(x,marg,a,b,A);v,s=relax(y,neg,i,j,B)
        visited+=1
        if k==0 and max(r,s)>0:continue
        if k>0:
            w=u+v
            if int(np.partition(w,len(w)-k)[-k:].sum())<r+s:continue
        new=cover(u,v,r,s,k)
        if new is None:continue
        if b==a+1 and j==i+1:
            assert len(new)<=k+1
            z=new
            stack.append((a,b,i,j))
        elif b-a>=j-i:
            mid=(a+b)//2
            stack.extend([(mid,b,i,j),(a,mid,i,j)])
        else:
            mid=(i+j)//2
            stack.extend([(a,b,mid,j),(a,b,i,mid)])
    return z,visited

def run(z):
    year,i,j,t=z
    ids,h,left,(L,X,P,ix), (N,Y,Q,iy) =problem(t)
    p=prefix(L,X,set());q=prefix(N,Y,set())
    a=prefix(N,Y,p); b=prefix(L,X,q)
    reuse=min(a,b,key=len)
    lower=max(len(p),len(q))
    initial=len(reuse)
    chosen,calls=rectangle_round(X,P,Y,Q,reuse,lower)
    assert lower<=len(chosen)<=initial<=len(p|q)
    def replay(Z):
        disclose=ids[sorted(Z)]
        gaps=[]
        for base,g,budgets,w in [(L,X,ix,0),(N,Y,iy,1)]:
            margin=base+g[:,list(Z)].sum(1)
            k=int(margin.argmax()); assert margin[k]>0
            e=budgets[k]
            # 801 = 2n+1. Scores below are in 1/801 microsecond units.
            ht=int(h[e])*801-int(left[e])
            hidden=(t>C)&(t<=H)
            hidden.flat[disclose]=False
            def score(s,v):
                u=np.where(hidden[:,s],v,t[:,s])*801
                return np.where(u<=ht,u,2*ht).sum()
            assert score(1-w,C+1)-score(w,H)>801*E
            gaps.append(ht)
        return [*gaps,' '.join(map(str,disclose))]
    out=[year,i,j,len(ids),int(bool(p))+int(bool(q)),len(p),len(q),len(p|q),initial,len(chosen),calls,len(P)*len(Q)]
    for choice in (p|q,reuse,chosen):out.extend(replay(choice))
    return out

def main(workers):
    path=ROOT/'results/window_round.csv'
    with ProcessPoolExecutor(workers) as pool, path.open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('year i j masked missing kpos kneg independent reuse rounded rectangles pairs'.split()+[name+'_'+s for name in ('union','reuse','round') for s in ('p801','q801','ids')])
        rows=[]
        for k,row in enumerate(pool.map(run,cases())):
            rows.append(row[:12]);writer.writerow(row)
            if k%100==0:print('processed',k,flush=True);f.flush()
    a=np.array(rows);assert len(a)==1173
    for num in (0,1,2):
        v=a[a[:,4]==num]
        print(num,len(v),v[:,7:].sum(0),'improved',sum(v[:,8]>v[:,9]),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=3)
    main(ap.parse_args().workers)
