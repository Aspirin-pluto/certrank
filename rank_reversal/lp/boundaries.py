"""Find all LP switches across both editions without using optimum sizes. Run in lp/ with python -B boundaries.py."""
import sys,csv,time,os
from pathlib import Path
import numpy as np
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'experiments'),str(root/'par2')]
import profiles,check_witnesses
from math import gcd
by=defaultdict(list)
for r in csv.DictReader((root/'results/tails_costs.csv').open()):
    y,i,j,c,n,m,l,u,k,I,_,t=map(int,r.values())
    if c==60 and y in (2025,2026):
        assert n==400 and k<=I<=t and l<u
        rs=by[y,i,j]
        if rs and rs[-1][2]==I:
            lo,hi,val=rs[-1]; assert hi==l
            rs[-1]=(lo,u,I)
        else:
            assert not rs or rs[-1][2]<I
            rs.append((l,u,I))
assert len(by)==102
if not __debug__:raise SystemExit('Enable assertions')

cc={y:profiles.load(y)[2] for y in (2025,2026)}
def task(key):
    y,i,j=key
    rows=by[key]
    assert all(r[1]==s[0] for r,s in zip(rows,rows[1:]))
    lo0=rows[0][0]
    cols=cc[y][:,[i,j]]
    C=60*10**6; H=5000*10**6
    curve=check_witnesses.sweep(*cols.T.tolist())
    flat=cols.ravel(); ids=np.flatnonzero((flat>C)&(flat<=H)); times=flat[ids]
    def side(w):
        ss=sorted([(h,int(left),g*(1-2*w)) for (h,left),g in curve.items() if g*(1-2*w)>lo0])
        hh,lf,g=map(np.array,zip(*ss))
        def cost(t):
            return np.where(t<=(hh-lf)[:,None],t,2*hh[:,None])
        act=cost(times)
        losses=np.where(ids%2==w,cost(H)-act,act-cost(C+1))
        assert losses.min()>=0
        return g,losses,np.sort(losses,axis=1).cumsum(axis=1)
    mats=list(map(side,range(2)))
    def split(l,u,I):
        # For cost I-1 we must hide h units. Find the largest integer
        # supported lead, clipped to the current kI interval.
        h=len(ids)-I+1
        assert 0<h<=len(ids)
        bound=l
        def pick(g,a,pre):
            keep=g-pre[:,h-1]>l
            return g[keep],a[keep]
        xy=[pick(*v) for v in mats]
        if any(len(g)==0 for g,a in xy):return l
        @lru_cache(None)
        def relax(w,i,j):
            g,a=xy[w]
            return int(g[i:j].max()),a[i:j].min(axis=0)
        cells=[(0,len(xy[0][0]),0,len(xy[1][0]))]
        while cells and bound<u:
            a,b,c,d=cells.pop()
            A,X=relax(0,a,b);B,Y=relax(1,c,d)
            # A nonnegative combination of the losses gives an upper
            # bound on the total lead. Try equal weights first.
            if A+B-int(np.partition(X+Y,h-1)[:h].sum())<=2*bound+1:continue
            z=frontier(A,B,X,Y,h,bound)
            if z<=bound:continue
            if b-a==d-c==1:bound=z
            elif b-a>=d-c:
                e=(a+b)//2
                cells.extend([(e,b,c,d),(a,e,c,d)])
            else:
                e=(c+d)//2
                cells.extend([(a,b,e,d),(a,b,c,e)])
        relax.cache_clear()
        return min(u,bound)
    return [(*key,l,u,I,split(l,u,I)) for l,u,I in rows]

def frontier(A,B,X,Y,h,stop):
    """Floor of max min of the two leads over fractional hidden mass h.
    If it is <=stop an upper bound no larger than stop also suffices.
    The projected polygon is the hull of all h-record lead vectors.
    """
    def best(r,s):
        if (r+s)*10**10<2**63:
            score=r*X+s*Y
        else:score=r*X.astype(object)+s*Y.astype(object)
        chosen=np.argpartition(score,h-1)[:h]
        return A-int(X[chosen].sum()),B-int(Y[chosen].sum())
    x,y=best(1,0)
    if x<=stop or x<=y:return x
    v,w=best(0,1)
    if w<=stop or w<=v:return w
    while True:
        # The chord from (x,y) to (v,w) crosses the diagonal.
        r,s=w-y,x-v
        if r==0 or s==0:return min(x,w)
        assert min(r,s)>0 and x>y and v<w
        f=gcd(r,s)
        r,s=r//f,s//f
        p,q=best(r,s)
        floor=(r*p+s*q)//(r+s)
        if floor<=stop or floor==(r*x+s*y)//(r+s):return floor
        if p==q:return p
        if p>q:x,y=p,q
        else:v,w=p,q

if __name__=='__main__':
    ts=time.time()
    jobs=list(by)
    print("Pairs",len(jobs),"plateaux",sum(map(len,by.values())),flush=True)
    with open(Path(__file__).resolve().parent/'breaks.csv','w',newline='') as f, ProcessPoolExecutor(int(os.getenv("LP_WORKERS","4"))) as pool:
        writer=csv.writer(f)
        writer.writerow('year i j low high kI split'.split())
        for num,rr in enumerate(pool.map(task,jobs),1):
            writer.writerows(rr)
            f.flush()
            print(num,'of',len(jobs),round(time.time()-ts,2),flush=True)
