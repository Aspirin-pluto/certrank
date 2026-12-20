"""Independent check of the strength of a fixed-size certificate.
Evaluate fixed limits using raw per-record losses, all four quotas and
independent integer subset search at the ceiling and the next tick. Compare against binary search
on one block per solver without the monotone crossing optimisation.
"""
from pathlib import Path
import csv,json
import numpy as np
from profiles import ROOT,H,S,load
from preset import search,score,reuse

def rows(name):
    return [{k:int(v) for k,v in r.items()} for r in csv.DictReader((ROOT/name).open())]
def pair(r):
    return r['year'],r['i'],r['j'],r.get('preset_s',r.get('p_s'))
def exact_by_groups(w,p,ids,loss,lead,h,goal):
    # Generic records are partitioned by actual side and early status.
    # Search sorted quotas directly, without folding, marking or path code.
    from itertools import accumulate
    from math import gcd
    from functools import lru_cache
    groups=[[] for _ in range(4)]
    for k,id0 in enumerate(ids):
        groups[2*int(w.flat[id0]>p)+int(id0%2)].append((int(loss[0,k]),int(loss[1,k]),k))
    a,b,c,d=groups
    for g in (a,b):
        g.sort()
        assert len({x+y for x,y,_ in g})<=1
    for g in (c,d):
        g.sort(key=lambda t:t[1])
        assert len({x for x,y,_ in g})<=1
    def sums(g,side):
        return list(accumulate((t[side] for t in g),initial=0))
    X,Y=[sums(g,0) for g in (a,b)],[sums(g,1) for g in (a,b)]
    cx,cy,dx,dy=sums(c,0),sums(c,1),sums(d,0),sums(d,1)
    from bisect import bisect_left
    @lru_cache(None)
    def step(g,n):
        if n<=1:return 0
        return gcd(step(g,n-1),groups[g][n-1][0]-groups[g][0][0])
    def subset(stack,lo,hi):
        if not stack:return [] if lo<=0<=hi else None
        lower=sum(X[g][k] for g,n,k in stack)
        upper=sum(X[g][n]-X[g][n-k] for g,n,k in stack)
        if lo>upper or hi<lower:return None
        if lo<=lower:return [v[2] for g,n,k in stack for v in groups[g][:k]]
        if upper<=hi:return [v[2] for g,n,k in stack for v in groups[g][n-k:n]]
        step0=gcd(*(step(g,n) for g,n,k in stack if k<n))
        if step0 and lo+(lower-lo)%step0>hi:return None
        (g,n,k),*other=stack
        if k==1 and not other:
            ix=bisect_left(groups[g],(lo,),0,n)
            if ix<n and groups[g][ix][0]<=hi:return [groups[g][ix][2]]
            return None
        for t in range(k-1,n):
            z=groups[g][t][0]
            if lower-X[g][k]+X[g][k-1]+z>hi:break
            nxt=([(g,t,k-1)] if k>1 else [])+other
            sub=subset(nxt,lo-z,hi-z)
            if sub is not None:return sub+[groups[g][t][2]]
        return None
    target=None
    for i in range(min(len(a),h)+1):
        for j in range(min(len(b),h-i)+1):
            lower=X[0][i]+X[1][j]
            upper=X[0][-1]-X[0][len(a)-i]+X[1][-1]-X[1][len(b)-j]
            total=lower+Y[0][i]+Y[1][j]
            for alpha in range(max(0,h-i-j-len(d)),min(len(c),h-i-j)+1):
                beta=h-i-j-alpha
                f=int(lead[0])-cx[alpha]-dx[beta]
                g=int(lead[1])-cy[alpha]-dy[beta]-total
                z=goal+(target is not None)
                if max(lower,z-g)>min(upper,f-z):continue
                stack=[(idx,n,k) for idx,n,k in [(0,len(a),i),(1,len(b),j)] if k]
                if min(f-lower,g+upper,(f+g)//2)>goal:
                    assert subset(stack,goal+1-g,f-goal-1) is None
                if target is None:
                    answer=subset(stack,goal-g,f-goal)
                    if answer is not None:target=answer+[t[2] for t in c[:alpha]+d[:beta]]
    assert target is not None and len(set(target))==len(target)==h
    return np.asarray(target,dtype=np.int64)

def main():
    profiles={y:load(y)[2] for y in [2025,2026]}
    opts={pair(r):r for r in rows('results/preset.csv') if r['exact']>=0}
    archive=[r for r in rows('audit/block_score.csv') if r['preset_s']]
    assert len(archive)==len(opts)==72
    records=[]
    for r in archive:
        y,i,j,p=pair(r); rr=opts[pair(r)]
        w=profiles[y][:,[rr['A'],rr['B']]]
        h=r['h']
        lo,hi=search.release(w,60*S)
        ids=np.flatnonzero((lo<hi).ravel())
        assert len(ids)-h==rr['tails']
        lead=[];loss=[]
        for s,d in enumerate((p*S,H)):
            price=score(w,d)
            lead.append(int(price[:,1-s].sum()-price[:,s].sum()))
            bad=score(np.where(np.arange(2)==s,hi,lo),d)
            loss.append((abs(price-bad)).ravel()[ids])
        lead=np.asarray(lead);loss=np.stack(loss)
        witness=exact_by_groups(w,p*S,ids,loss,lead,h,r["exact"])
        remain=np.setdiff1d(ids,ids[witness])
        x=lo.copy();z=hi.copy()
        for idx in remain:x.flat[idx]=z.flat[idx]=w.flat[idx]
        checked=[int((score(x[:,1-a],d)-score(z[:,a],d)).sum()) for a,d in enumerate((p*S,H))]
        assert min(checked)==r['exact']
        prefixes=[]
        for s in [0,1]:
            k=np.flatnonzero(ids%2==s)
            order=k[np.argsort(w.ravel()[ids[k]],kind='stable')]
            prefixes.append(np.column_stack((np.zeros(2,dtype=np.int64),loss[:,order].cumsum(axis=1))))
        def enough(target):
            a,b=prefixes
            for j0 in range(max(0,h+1-b.shape[1]),min(h,a.shape[1]-1)+1):
                j1=h-j0
                dx,dy=a[:,j0:]-a[:,:a.shape[1]-j0]
                ux,uy=b[:,j1:]-b[:,:b.shape[1]-j1]
                last=ux.searchsorted(lead[0]-target-dx,side='right')-1
                if ((last>=0)&(uy[last]+dy<=lead[1]-target)).any():return True
            return False
        assert enough(r['both_blocks']) and not enough(r['both_blocks']+1)
        if r['both_blocks']<=800*S<r['exact']:
            k2=len(ids)-max(len(reuse(ids,loss,lead-800*S-1,s)) for s in (0,1))
            print('crossing',y,i,j,p,'budget',r['budget'],'reuse at 2s',k2,'leads',checked,flush=True)
        records.append(dict(year=y,i=i,j=j,A=rr['A'],B=rr['B'],p=p,lead_total_us=checked,
                            omitted_ids=sorted(map(int,ids[witness])),blocked=r['both_blocks']))
    with (ROOT/'audit'/'group_witnesses.jsonl').open('w') as f:
        for r in records:print(json.dumps(r,separators=(',',':')),file=f)
    print('PASS',len(records),'fixed budgets. Inclusion and exclusion at adjacent microseconds. Block optima verified.')
if __name__=='__main__':main()
