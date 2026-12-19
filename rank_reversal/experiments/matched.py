"""Keep the original 280 pairs and decide whether any margin breaks equality.
Only the top integer threshold in each nonempty count band needs testing.
"""
from collections import defaultdict,Counter
from functools import lru_cache
from bisect import bisect_right,bisect_left
from math import gcd
from pathlib import Path
import ctypes as ct,numpy as np,os,subprocess,csv,tempfile,sys
from concurrent.futures import ProcessPoolExecutor
import frontier as ft
from profiles import ROOT,load,S,H
import check_witnesses

@lru_cache(maxsize=4)
def data(year):return load(year)[2]
def lists(row,sites,active):
    h,cap,ip,iq,i,j,f,g,M,N=map(int,row)
    p,pl,_,s=sites[ip];a,b=active[s],active[1-s]
    va=[2*p-x for x in reversed(a[:bisect_right(a,p-pl)])]
    vb=[x-60*S-1 for x in b[:bisect_right(b,p-pl)]]
    assert sum(va[:i])+sum(vb[:j])==M
    assert sum(va[len(va)-i:])+sum(vb[len(vb)-j:])==N
    from capacity import shifts
    a,i=shifts(va,i);b,j=shifts(vb,j)
    base=sum(a[:i])+sum(b[:j])
    return a,i,b,j,base+max(0,cap-g-M),base+min(N-M,f-cap-M)
def solve(a,i,b,j,L,U,lim=100000):
    # Depth-first fixed-quota search. Reject by attainable extremes or residue.
    steps=0
    if i>j:a,i,b,j=b,j,a,i
    xs=a+b
    pref=[0]
    for v in xs:pref.append(v+pref[-1])
    n,k=len(xs),len(a)
    div=[0]*(n+1)
    for index in range(n-2,-1,-1):
        if index==k-1:continue
        div[index]=gcd(div[index+1],xs[index+1]-xs[index])
    def go(pos,take,until,lo,hi):
        nonlocal steps
        steps+=1
        if steps>lim:raise OverflowError
        follow=until<n
        mn=pref[pos+take]-pref[pos];mx=pref[until]-pref[until-take]
        base=mn
        if follow:mn+=pref[k+j]-pref[k];mx+=pref[n]-pref[n-j]
        lo=max(mn,lo);hi=min(mx,hi)
        if lo>hi:return False
        if lo==mn or hi==mx:return True
        d=gcd(div[pos] if take else 0,div[k] if follow else 0)
        if d and lo+(mn-lo)%d>hi:return False
        if take==0 or take==until-pos:
            return follow and go(k,j,n,lo-base,hi-base)
        if take==1 and not follow:
            now=bisect_left(xs,lo,pos,until)
            return now<until and xs[now]<=hi
        return go(pos+1,take-1,until,lo-xs[pos],hi-xs[pos]) or go(pos+1,take,until,lo,hi)
    try:ok=go(0,i,k,L,U)
    except OverflowError:return -1
    return int(ok)
def decide(job):
    key,rs=job
    def ans(mode,h=-1,theta=-1,unknown=0):return (*key,mode,h,theta,unknown)
    for r in rs:
        if r['overlap']<r['high']:return ans('range',r['h'],r['high'])
    gaps={r['h']:r['high'] for r in rs if max(r['spacing'],r['single'])<r['high']}
    if not gaps:return ans('covered')
    y,i,j=key;cols=data(y)[:,[i,j]].T.tolist()
    c=60*S;F=rs[0]['low'];check_witnesses.C=c
    sites=sorted(((t,int(l),abs(v),int(v<0)) for (t,l),v in check_witnesses.sweep(*cols).items() if abs(v)>F),key=lambda x:(x[0],-x[1]))
    vals=np.array([(t,k) for k,col in enumerate(cols) for t in col if c<t<=H],dtype=np.int64)
    m=len(vals);out=np.zeros((m+1,11),dtype=np.int64);ops=np.zeros(2,dtype=np.int64)
    with tempfile.TemporaryDirectory() as tmp:
        f=os.fsencode(Path(tmp)/'unresolved')
        ft.lib(m,vals,len(sites),np.array(sites,dtype=np.int64),c+1,H,F,out,ops,f)
        rows=np.fromfile(f,dtype=np.int64).reshape(-1,10)
    active=[sorted(t for t in col if c<t<=H) for col in cols]
    unknown=0
    for h,theta in sorted(gaps.items()):
        assert out[h,0]==theta==out[h,3] and theta>max(out[h,2],out[h,4])
        candidates=[row for row in rows if row[0]==h and row[1]==theta]
        assert candidates
        state=0
        for row in candidates:
            result=solve(*lists(row,sites,active))
            if result==1:state=1;break
            if result<0:state=-1
        if state==0:return ans('discrete',h,theta)
        if state<0:unknown+=1
    return ans('open' if unknown else 'exhaustive',unknown=unknown)
def main(workers):
    cases=defaultdict(list)
    with (ROOT/'results/bands.csv').open() as f:
        for row in csv.DictReader(f):
            if int(row['year'])>=2025 or row['c']!='60':continue
            r={k:int(v) for k,v in row.items()}
            cases[r['year'],r['i'],r['j']].append(r)
    # Cross-check the fixed-quota search against explicit sums, including empty lists.
    from itertools import combinations
    from random import Random
    gen=Random(127)
    for _ in range(1200):
        a,b=[sorted(gen.randrange(0,100) for j in range(gen.randrange(10))) for k in range(2)]
        i,j=gen.randrange(len(a)+1),gen.randrange(len(b)+1)
        sums={sum(x)+sum(y) for x in combinations(a,i) for y in combinations(b,j)}
        L=gen.randrange(min(sums)-2,max(sums)+3)
        U=L+gen.randrange(5)
        assert solve(a,i,b,j,L,U)==int(any(L<=v<=U for v in sums))
        from capacity import shifts
        va,ia=shifts(a,i);vb,jb=shifts(b,j)
        base=sum(va[:ia])+sum(vb[:jb])
        original=sum(a[:i])+sum(b[:j])
        assert solve(va,ia,vb,jb,L+base-original,U+base-original)==int(any(L<=v<=U for v in sums))
    jobs=[(k,v) for k,v in cases.items() if v[0]['low']<=400*S<v[-1]['high']]
    assert len(jobs)==280
    with tempfile.TemporaryDirectory() as tmp:
        so=Path(tmp)/'frontier.so'
        subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-fPIC','-shared',str(ROOT/'experiments/frontier.cpp'),'-o',str(so)],check=True)
        with ProcessPoolExecutor(workers,initializer=ft.init,initargs=(so,)) as pool: rows=list(pool.map(decide,jobs))
    with (ROOT/'results/matched.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['year','i','j','status','h','theta','open']);w.writerows(rows)
    print(Counter(t[3] for t in rows),[t for t in rows if t[3]=='open'][:10])
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=4)
    main(p.parse_args().workers)
