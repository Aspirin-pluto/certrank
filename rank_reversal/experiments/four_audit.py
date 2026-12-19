"""Independent census of the four late-record groups, directly from CSV logs.

In a copy of the supplement, run python -B experiments/four_audit.py
to regenerate results/four_audit.csv. No reference optima or incumbent lists
are read. The two-class maximum is obtained by a direct C++ scan of integer
counts, with no breakpoint shortcuts. For every maximizing site pair and E
count, this script evaluates every four-way split and classifies the proof.

The final small-case enumeration audits narrow configurations only. It
never contributes to the test's classification or to the count bound.
"""
from collections import Counter, defaultdict
from ctypes import CDLL, c_int, c_int64, POINTER
from itertools import combinations, accumulate
from math import comb
from pathlib import Path
import argparse, csv, os, subprocess, sys, tempfile


HERE=Path(__file__).resolve().parent
LOW=60*10**6+1
HORIZON=5000*10**6
STAGES=('excluded','open','spacing','endpoint','only_late_a','middle')


def build(tmp):
    so=Path(tmp)/'four.so'
    subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-fPIC','-shared',
                    str(HERE/'four_audit.cpp'),'-o',str(so)],check=True)
    audit=CDLL(str(so)).audit
    ptr=POINTER(c_int64)
    audit.argtypes=[c_int,ptr,c_int,ptr,c_int64,c_int64,c_int,ptr]
    audit.restype=c_int
    return audit


def all_counts(audit,late,sites):
    def flat(rows):
        return (c_int64*sum(map(len,rows)))(*(v for row in rows for v in row))
    limit=256
    records,events=flat(late),flat(sites)
    while True:
        out=(c_int64*(3*limit+1))()
        total=audit(len(late),records,len(sites),events,LOW,HORIZON,limit,out)
        assert total>0
        if total<=limit:
            return out[0],[tuple(out[3*i+1:3*i+4]) for i in range(total)]
        limit=total


def prefix(xs):
    return [0,*accumulate(xs)]


def evaluate(late,pair,h,quotas):
    (p,pl,u,a),(q,ql,v,b)=pair
    assert a!=b and (p,-pl)<(q,-ql)
    cap=2*p-LOW
    D=(2*q if q-ql<HORIZON else HORIZON)-LOW
    Ea,Eb,La,Lb=[],[],[],[]
    middle=0
    for t,s in late:
        first=t if t<=p-pl else 2*p
        second=t if t<=q-ql else 2*q
        x=2*p-first if s==a else first-LOW
        y=second-LOW if s==a else D+LOW-second
        if s==a and t<=p-pl:
            Ea.append(x)
            assert x+y==cap
        elif s==b and t<=p-pl:
            Eb.append(x)
            assert x+y==D
        elif s==a:
            La.append(y)
            middle+=int(t<=q-ql and t<=D+2*LOW-p)
            assert x==0
        else:
            Lb.append(y)
            assert x==cap
    for g in (Ea,Eb,La,Lb):
        g.sort()
    def adjacent(g):
        return max((y-x for x,y in zip(g,g[1:])),default=0)
    ga,gb=adjacent(Ea),adjacent(Eb)
    ma,mb=prefix(Ea),prefix(Eb)
    Ma,Mb=prefix(reversed(Ea)),prefix(reversed(Eb))
    ya,yb=prefix(La),prefix(Lb)
    for e in quotas:
        stages=Counter()
        open_rows=[]
        for i in range(max(0,e-len(Lb)),min(len(Ea),e)+1):
            for j in range(max(0,h-e-len(La)),min(len(Eb),h-e)+1):
                la,lb=h-e-j,e-i
                L=i*cap+j*D+ya[la]+yb[lb]-v
                U=u-lb*cap
                lower=ma[i]+mb[j]
                upper=Ma[i]+Mb[j]
                gap=max(ga if 0<i<len(Ea) else 0,gb if 0<j<len(Eb) else 0)
                if max(lower,L)>min(upper,U):
                    kind='excluded'
                elif e==0 and j==0 and middle>=h:
                    kind='middle'
                elif i+j+lb==0:
                    kind='only_late_a'
                elif L<=lower or U>=upper:
                    kind='endpoint'
                elif U-L+1>=gap:
                    kind='spacing'
                else:
                    kind='open'
                    open_rows.append((i,j,L,U))
                stages[kind]+=1
        assert stages
        best=max(stages,key=STAGES.index)
        # Check the few unresolved tuples without appealing to a solver.
        tested=success=0
        if best=='open':
            for i,j,L,U in open_rows:
                size=comb(len(Ea),i)*comb(len(Eb),j)
                if size>10**6:
                    continue
                tested+=1
                found=any(L<=sum(x)+sum(y)<=U
                          for x in combinations(Ea,i) for y in combinations(Eb,j))
                success+=int(found)
        yield dict(e=e,stage=best,splits=sum(stages.values()),
                   **{'n_'+k:stages[k] for k in STAGES},
                   enumerated=tested,feasible=success)


def report(rows):
    print('4-way splits',sum(r['splits'] for r in rows))
    for group in [3,8,9]:
        agg=defaultdict(list)
        keys='year i j first p left_p q left_q e'.split()
        for r in rows:
            agg[tuple(r[k] for k in keys[:group])].append(r)
        counts=Counter(max((r['stage'] for r in data),key=STAGES.index)
                       for data in agg.values())
        print('Groups',group,len(agg),dict(counts))
        if group==8:
            residual=[data for data in agg.values() if
                      max((r['stage'] for r in data),key=STAGES.index)=='open']
            print('Residual sites independently feasible',
                  sum(any(r['feasible'] for r in data) for data in residual),'of',len(residual))


def main(root,out):
    sys.path.insert(0,str(root/'par2'))
    from check_witnesses import read,sweep,C,H,T
    assert C+1==LOW and H==HORIZON
    rows=[]
    total_sites=0
    total_size=0
    with tempfile.TemporaryDirectory() as tmp:
        audit=build(tmp)
        for key,_,cols in read(root):
            curve=sweep(*cols)
            if min(curve.values())>=-T or max(curve.values())<=T:
                continue
            hi=[[H if C<t<=H else t for t in col] for col in cols]
            lo=[[C+1 if C<t<=H else t for t in col] for col in cols]
            if any(max(sweep(hi[z],lo[1-z]).values())>T for z in (0,1)):
                continue
            late=[(t,z) for z,col in enumerate(cols) for t in col if C<t<=H]
            sites=sorted(((h,int(left),abs(g)-T-1,int(g<0)) for (h,left),g in curve.items()
                          if abs(g)>T),key=lambda z:(z[0],-z[1]))
            a=sum(z[3]==0 for z in sites)
            total_sites+=a*(len(sites)-a)
            h,hits=all_counts(audit,late,sites)
            total_size+=len(late)-h
            choices=defaultdict(list)
            for i,j,e in hits:
                choices[i,j].append(e)
            for (i,j),quotas in choices.items():
                p,pl,u,s=sites[i]
                q,ql,v,_=sites[j]
                for r in evaluate(late,(sites[i],sites[j]),h,quotas):
                    rows.append(dict(year=key[0],i=key[1],j=key[2],first=s,
                                     p=p,left_p=pl,q=q,left_q=ql,h=h,**r))
    print('Site pairs',total_sites,'sum of disclosure bounds',total_size)
    report(rows)
    out.mkdir(exist_ok=True,parents=True)
    with (out/'four_audit.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,default=HERE.parent)
    ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    main(args.root,args.out or args.root/'results')
