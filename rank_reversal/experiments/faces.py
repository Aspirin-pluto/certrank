"""Minimum-total certificates at the frozen 60s release and 1s margin.

Run from the supplement root: python -B experiments/faces.py
Reads only the timing sources. The optimiser scans all two-count optima using
four_audit.cpp. No results, hash joins on solver pairs, or four-class splits
are used as inputs. Exact enumeration applies only to residual small ties.
"""
import argparse,csv
from collections import Counter,defaultdict
from itertools import combinations
from math import comb
from pathlib import Path
import sys,tempfile

ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/'experiments'))
sys.path.insert(0,str(ROOT/'par2'))
import four_audit as audit
from profiles import cases
from check_witnesses import C,H,T,S,sweep

ELL=C+1
YEARS=(2021,2022,2023,2024,2025,2026,20260)

def tie(data,k):
    """Cut one quota by total loss. Entries have the form (x,y)."""
    assert 0<=k<=len(data)
    if k==0:return 0,0,0,0,0,[],0
    ordered=sorted((x+y,x) for x,y in data)
    assert all(b[1]>=a[1] for a,b in zip(ordered,ordered[1:]))
    cut=ordered[k-1][0]
    forced=[x for t,x in ordered if t<cut]
    free=[x for t,x in ordered if t==cut]
    take=k-len(forced)
    X=sum(forced)+sum(free[:take])
    N=sum(forced)+sum(free[-take:])
    Y=sum(sorted(y for x,y in data)[:k])
    total=sum(t for t,x in ordered[:k])
    delta=max(b-a for a,b in zip(free,free[1:])) if take<len(free) else 0
    assert X==sum(sorted(x for x,y in data)[:k]) and X<=N<=total-Y
    return X,N,Y,total,delta,free,take

def assess(records,first,second,h,e,limit=10**6):
    p,pl,u,s=first
    q,ql,v,rival=second
    assert (p,-pl)<(q,-ql) and s!=rival and p-pl>=ELL
    ch=H if q-ql==H else 2*q
    cap=2*p-ELL
    E=[];R=[]
    for t,j in records:
        cp=t if t<=p-pl else 2*p
        cq=t if t<=q-ql else 2*q
        x=2*p-cp if j==s else cp-ELL
        y=cq-ELL if j==s else ch-cq
        (E if (j==s)==(t<=p-pl) else R).append((x,y))
    a,A,ye,t1,d1,x,i=tie(E,e)
    b,B,yr,t2,d2,z,j=tie(R,h-e)
    X,N,Y,total,delta=a+b,A+B,ye+yr,t1+t2,max(d1,d2)
    assert X<=u and yr+max(0,e*cap-u)<=v
    assert total>=max(X,e*cap)+yr
    common=Y==total-N
    same=ye==0 and total==max(X,e*cap)+yr
    assert common or (q-ql==H and not same)
    lo=total-v
    ticks=u-lo+1
    scalar=Y<=v and ticks>0
    overlap=max(X,lo)<=min(N,u)
    assert (not overlap or scalar) and (not common or scalar==overlap)
    left=lo<=X<=u
    right=lo<=N<=u
    wide=overlap and ticks>=delta
    if not scalar: stage='excluded'
    elif not overlap: stage='off_face'
    elif left or right: stage='extreme'
    elif wide: stage='spacing'
    else: stage='narrow'
    # A positive or negative classification below is independent of the
    # sufficient test. A failed search excludes all choices only if common.
    if stage=='narrow':
        possible=comb(len(x),i)*comb(len(z),j)
        value=-1
        if possible<=limit:
            base=X-sum(x[:i])-sum(z[:j])
            ok=any(lo<=base+sum(vx)+sum(vz)<=u
                   for vx in combinations(x,i) for vz in combinations(z,j))
            if ok or common:value=int(ok)
    else:
        possible=0
        value=-1 if stage=='off_face' else int(stage!='excluded')
    return dict(first=s,p=p,left_p=pl,q=q,left_q=ql,e=e,u=u,v=v,
                X=X,N=N,Y=Y,total=total,Y_E=ye,Y_R=yr,delta=delta,ticks=ticks,
                same=int(same),common=int(common),scalar=int(scalar),overlap=int(overlap),
                left=int(left),right=int(right),width=int(wide),stage=stage,
                residual_size=possible,feasible=value)

def generate(years):
    with tempfile.TemporaryDirectory() as tmp:
        raw=audit.build(tmp)
        for (year,i,j),_,cols in cases(years):
            n=len(cols[0]);eta=S*n
            curve=sweep(*cols)
            if min(curve.values())>=-eta or max(curve.values())<=eta:continue
            high=[[H if C<t<=H else t for t in col] for col in cols]
            low=[[ELL if C<t<=H else t for t in col] for col in cols]
            if any(max(sweep(high[s],low[1-s]).values())>eta for s in (0,1)):continue
            late=[(t,s) for s,col in enumerate(cols) for t in col if C<t<=H]
            sites=sorted(((h,int(left),abs(g)-eta-1,int(g<0)) for (h,left),g in curve.items()
                          if abs(g)>eta),key=lambda z:(z[0],-z[1]))
            h,hits=audit.all_counts(raw,late,sites)
            assert hits
            for p,q,e in sorted(hits):
                yield dict(year=year,i=i,j=j,m=len(late),h=h,
                           **assess(late,sites[p],sites[q],h,e))

def report(rows):
    bypair=defaultdict(list)
    bysite=defaultdict(list)
    for r in rows:
        key=(r['year'],r['i'],r['j'])
        bypair[key].append(r)
        bysite[key+tuple(r[t] for t in ('first','p','left_p','q','left_q'))].append(r)
    print('triples',len(rows),Counter(r['stage'] for r in rows))
    print('sites',len(bysite),'pairs',len(bypair))
    for name in ('same','common','scalar','overlap','left','right','width','extreme','passing','strong','positive','negative','open'):
        def test(r):
            if name=='extreme':return r['left'] or r['right']
            if name=='passing':return r['stage'] in ('extreme','spacing')
            if name=='strong':return r['stage'] in ('extreme','spacing') and r['common']
            if name=='positive':return r['feasible']==1
            if name=='negative':return r['feasible']==0
            if name=='open':return r['feasible']==-1
            return bool(r[name])
        print(name,'triples',sum(map(test,rows)),
              'sites(any)',sum(any(map(test,t)) for t in bysite.values()),
              'pairs(any)',sum(any(map(test,t)) for t in bypair.values()),
              'pairs(all)',sum(all(map(test,t)) for t in bypair.values()))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--years',type=int,nargs='+',default=YEARS)
    p.add_argument('--out',type=Path,default=ROOT/'results/faces.csv')
    args=p.parse_args()
    rows=list(generate(args.years))
    with args.out.open('w',newline='') as f:
        file=csv.DictWriter(f,fieldnames=list(rows[0]))
        file.writeheader()
        file.writerows(rows)
    for ys in ((2021,2022,2023,2024),(2025,),(2026,),(20260,)):
        if not any(y in args.years for y in ys):continue
        print('years',ys)
        report([r for r in rows if r['year'] in ys])
