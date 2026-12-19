"""Classify R5 count-bound targets from the raw timing tables.

Stage 1 uses sorted losses, extrema, adjacent gaps and counts. It never
calls a solver, builds a disclosure list or opens a previous result.
Stage 2 reads the chosen quotas, constructs lists, and checks both wins.
Stage 3 (check_intervals.py) is deliberately separate from this program.
Run from the supplement root with python -B experiments/intervals.py.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,csv,json,sys
from collections import Counter
import numpy as np
from coupled import SitePairs,LOW,H,cases,problem
ROOT=Path(__file__).resolve().parents[1]
STAGES=('middle','extreme','spacing','unknown','excluded')


def surviving_counts(pairlist,h):
    """All sites and e at h. Initial rejection drops X_R and the surcharge."""
    for s,g in enumerate(pairlist):
        r0=np.maximum(0,h-g.max_e)
        bill=g.remaining_bill(np.minimum(r0,g.nr))
        for j in np.flatnonzero((r0<=g.nr)&(bill<=g.v)):
            x,y,E=g.X[g.x[j]],g.Y[g.y[j]],g.E[g.x[j]]
            def prefix(v):
                return np.r_[0,np.sort(v).cumsum()]
            xe,xr,yr=prefix(x[E]),prefix(x[~E]),prefix(y[~E])
            e=np.arange(max(0,h-len(yr)+1),h-r0[j]+1)
            r=h-e
            ok=(xe[e]+xr[r]<=g.u[j])&(yr[r]+np.maximum(0,e*g.cap[j]-g.u[j])<=g.v[j])
            if ok.any():
                yield s,int(j),e[ok]


def bound(pairs,m):
    """Start at a relaxed upper limit on the hidden count, without an incumbent."""
    def loose(h):
        for g in pairs:
            r=np.maximum(0,h-g.max_e)
            if np.any((r<=g.nr)&(g.remaining_bill(np.minimum(r,g.nr))<=g.v)):
                return True
        return False
    lo,hi=0,m+1
    while hi-lo>1:
        k=(lo+hi)//2
        if loose(k):lo=k
        else:hi=k
    for h in range(lo,-1,-1):
        sites=list(surviving_counts(pairs,h))
        if sites:return h,sites
    raise ArithmeticError("No eligible pair")


def raw_classes(ids,t,s,p,p0,q,q0):
    """Chronological order, arrays indexed by uncertain record (not raw row)."""
    times=t.ravel()[ids]
    first=(ids%2==s)
    early=times<=p0
    high=H if q0==H else 2*q
    f=2*p-LOW
    g=high-LOW
    qa=np.where(times<=q0,times,2*q)
    x=np.where(early,np.where(first,2*p-times,times-LOW),np.where(first,0,f))
    y=np.where(first,qa-LOW,high-qa)
    groups=[np.flatnonzero(mask) for mask in
            (first&early,~first&early,first&~early,~first&~early)]
    assert (x+y)[groups[0]].tolist()==[f]*len(groups[0])
    assert (x+y)[groups[1]].tolist()==[g]*len(groups[1])
    groups=[a[np.argsort((x if k<2 else y)[a],kind='stable')] for k,a in enumerate(groups)]
    d=int((first&~early&(times<=q0)&(times<=high-p+LOW)).sum())
    return f,g,d,x,y,groups


def metrics(x,z):
    a=x[z]
    sums=np.r_[0,a.cumsum()]
    return sums,sums[-1]-sums[::-1],int(np.diff(a).max(initial=0))


from itertools import accumulate
def segments(values,k,w):
    """Intervals for each way to allocate k records across separated blocks."""
    if k==0 or k==len(values):
        x=int(sum(map(int,values))) if k else 0
        return 0, [(x,x)]
    blocks=[]
    for t in map(int,values):
        if not blocks or t-blocks[-1][-1]>w:blocks.append([])
        blocks[-1].append(t)
    def tuples():
        prefixes=[[0,*accumulate(b)] for b in blocks]
        sizes=[len(b) for b in blocks]
        tail=list(accumulate(sizes[::-1],initial=0))[::-1]
        def branch(z,need,lo,hi):
            if z==len(sizes):
                assert need==0
                yield lo,hi
                return
            p=prefixes[z]
            for r in range(max(0,need-tail[z+1]),min(need,sizes[z])+1):
                yield from branch(z+1,need-r,lo+p[r],hi+p[-1]-p[sizes[z]-r])
        yield from branch(0,k,0,0)
    return len(blocks)-1,list(tuples())


def split_test(x,z,i,j,L,U):
    p,a=segments(x[z[0]],i,U-L+1)
    q,b=segments(x[z[1]],j,U-L+1)
    return p+q,len(a)*len(b),sum(max(u+v,L)<=min(r+s,U) for u,r in a for v,s in b)


def classify(case):
    year,si,sj,t=case
    ids,ticks,left,a,b=problem(t)
    if np.any(a[0]>0) or np.any(b[0]>0):return
    m=len(ids)
    games=a,b
    pairs=[SitePairs(s,ids,t.ravel()[ids],ticks,left,games) for s in (0,1)]
    h,surv=bound(pairs,m)
    header=dict(year=year,i=si,j=sj,m=m,h=h,bound=m-h)
    site_rows=[]
    blocks=[]
    for s,pos,es in surv:
        gp=pairs[s]
        ix,iy=gp.x[pos],gp.y[pos]
        k,l=games[s][3][ix],games[1-s][3][iy]
        p,q=int(ticks[k]),int(ticks[l])
        pl,ql=int(left[k]),int(left[l])
        u,v=int(gp.u[pos]),int(gp.v[pos])
        c,d0,d,x,y,z=raw_classes(ids,t,s,p,p-pl,q,q-ql)
        assert np.array_equal(gp.X[ix],x) and np.array_equal(gp.Y[iy],y)
        ma,Ma,da=metrics(x,z[0]);mb,Mb,db=metrics(x,z[1])
        Ya,Yb=[np.r_[0,y[li].cumsum()] for li in z[2:]]
        for e in map(int,es):
            r=h-e
            stats=Counter()
            best=10;keep={}
            # e = i + b, h-e = j + a. i,j are early counts, a,b late counts.
            for bi in range(max(0,e-len(z[0])),min(e,len(z[3]))+1):
                i=e-bi
                for j in range(max(0,r-len(z[2])),min(r,len(z[1]))+1):
                    ai=r-j
                    L=int(i*c+j*d0+Ya[ai]+Yb[bi]-v)
                    U=int(u-bi*c)
                    M=int(ma[i]+mb[j]);N=int(Ma[i]+Mb[j])
                    delta=max(da if 0<i<len(z[0]) else 0,db if 0<j<len(z[1]) else 0)
                    overlap=max(M,L)<=min(N,U)
                    endpoint=overlap and (M>=L or N<=U)
                    spacing=overlap and U-L+1>=delta
                    middle=e==0 and h<=d and j==0
                    if middle:assert endpoint and spacing
                    kind=0 if middle else 1 if endpoint else 2 if spacing else 3 if overlap else 4
                    if kind==3:
                        ng,count,nfit=split_test(x,z,i,j,L,U)
                        blocks.append(dict(**header,first=s,p=p,left_p=pl,q=q,left_q=ql,e=e,
                                           na=i,nb=j,la=ai,lb=bi,L=L,U=U,delta=delta,
                                           jumps=ng,allocations=count,passing=nfit))
                    stats[kind]+=1
                    stats['width']+=int(spacing)
                    # Prefer a witness also certified by width among equal stages.
                    if kind<best or (kind==best and spacing and not keep['width']):
                        best=kind
                        keep=dict(na=i,nb=j,la=ai,lb=bi,L=L,U=U,minsum=M,maxsum=N,
                                  delta=delta,width=int(spacing))
            assert best<=4
            site_rows.append(dict(**header,first=s,p=p,left_p=pl,q=q,left_q=ql,
                                  u=u,v=v,e=e,d=d,stage=STAGES[best],**keep,
                                  n_width=stats['width'],**{'n_'+name:stats[vv] for vv,name in enumerate(STAGES)}))
    idx=min(range(len(site_rows)),key=lambda k:(STAGES.index(site_rows[k]['stage']),-site_rows[k]['width']))
    z=site_rows[idx]
    summary=dict(**header,stage=z['stage'],sites=len(surv),site_counts=len(site_rows),
                 width_any=int(any(r['n_width'] for r in site_rows)),
                 all_sites=int(all(any(r['stage'] in STAGES[:3] for r in site_rows if
                             (r['first'],r['p'],r['left_p'],r['q'],r['left_q'])==key)
                             for key in set((r['first'],r['p'],r['left_p'],r['q'],r['left_q']) for r in site_rows))),
                 selected=idx,candidates=len(games[0][2])*len(games[1][2]))
    return summary,site_rows,blocks


def construct(case,summary,z):
    """Materialize one set only after all interval predictions are written."""
    if z['stage'] not in STAGES[:3]:return
    year,i,j,t=case
    ids,ticks,left,ga,gb=problem(t)
    s,p,q,pl,ql=[z[k] for k in ('first','p','q','left_p','left_q')]
    c,d0,d,x,y,groups=raw_classes(ids,t,s,p,p-pl,q,q-ql)
    L,U=z['L'],z['U']
    cnt=[z[k] for k in ('na','nb','la','lb')]
    chosen=[list(g[:w]) for g,w in zip(groups,cnt)]
    total=z['minsum']
    if L<=total<=U:pass
    elif L<=z['maxsum']<=U:
        for m in range(2):
            chosen[m]=list(groups[m][len(groups[m])-cnt[m]:])
        total=z['maxsum']
    else:
        assert z['width'] and total<L
        # Move by adjacent exchanges from a prefix to a suffix. Each
        # intermediate list has exactly the required number of entries.
        for m in range(2):
            g=groups[m];n=len(g);k=cnt[m]
            for a in reversed(range(k)):
                for pos in range(a,n-k+a):
                    assert chosen[m][a]==g[pos]
                    change=int(x[g[pos+1]]-x[g[pos]])
                    assert 0<=change<=z['delta']
                    chosen[m][a]=g[pos+1]
                    total+=change
                    if total>=L:break
                if total>=L:break
            if total>=L:break
    assert L<=total<=U
    hidden=[a for grp in chosen for a in grp]
    assert len(hidden)==len(set(hidden))==z['h']
    assert int(x[hidden].sum())<=z['u'] and int(y[hidden].sum())<=z['v']
    ds=sorted(set(map(int,ids))-set(map(int,ids[hidden])))
    assert len(ds)==z['bound']
    return dict(year=year,i=i,j=j,k=len(ds),first=s,p801=801*p-pl,q801=801*q-ql,
                e=z['e'],quota=cnt,stage=z['stage'],sum_early=total,disclosed=ds)


def write(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader();w.writerows(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--out',type=Path,default=ROOT/'results')
    parser.add_argument('--predict-only',action='store_true')
    args=parser.parse_args();folder=args.out;folder.mkdir(exist_ok=True,parents=True)
    jobs=list(cases())
    with ProcessPoolExecutor(args.workers) as pool:
        outcomes=list(pool.map(classify,jobs))
    results=[k for k in outcomes if k]
    summary=[k[0] for k in results]
    sites=[r for _,rows,_ in results for r in rows]
    blocks=[r for _,_,bl in results for r in bl]
    write(folder/'interval_blocks.csv',blocks)
    write(folder/'intervals.csv',summary)
    write(folder/'interval_sites.csv',sites)
    for field in ['m','bound','sites','site_counts','width_any','all_sites','candidates']:
        print(field,sum(r[field] for r in summary))
    for year in [2021,2022,2023,2024,None]:
        panel=[r for r in summary if year is None or r['year']==year]
        print(year or 'All',len(panel),Counter(r['stage'] for r in panel))
    print('Predictions complete, before list construction',flush=True)
    if args.predict_only:return
    with (folder/'interval_witnesses.jsonl').open('w') as f:
        for case,res in zip(jobs,outcomes):
            if res is None:continue
            entry,options,_=res
            record=construct(case,entry,options[entry['selected']])
            if record is not None:print(json.dumps(record,separators=(',',':')),file=f)


if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable Python assertions')
    main()
