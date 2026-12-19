"""Compute the Tails thresholds directly from the two realised PAR-2 columns.
Compare against the full optimum only after constructing the Tails profile.
"""
from collections import Counter,defaultdict
from fractions import Fraction
from bisect import bisect_right
import csv
from statistics import fmean
import numpy as np
from profiles import cases,ROOT,H,S
from domain import Domain

def thresholds(cols,a,c,H,F):
    """T[h], h=0,...,m, clipped below at the largest public total lead F."""
    assert a<=c and c+1<H and len(cols[0])==len(cols[1])
    ev=sorted({a,c+1,H}|{int(t) for col in cols for t in col if a<=t<=H})
    budget=np.repeat(np.array(ev,dtype=np.int64),2)[1:]
    cutoff=budget-np.arange(len(budget))%2
    def prefix(ts):
        return np.cumsum(np.array([0]+ts,dtype=np.int64))
    def full(col):
        runs=sorted(map(int,col))
        j=np.searchsorted(runs,cutoff,side='right')
        return prefix(runs)[j]+2*budget*(len(runs)-j)
    g=full(cols[1])-full(cols[0])
    hi=np.where(cutoff>=H,H,2*budget)
    lo=np.where(cutoff>=c+1,c+1,2*budget)
    late=[sorted(int(t) for t in col if c<t<=H) for col in cols]
    best=[int(F)]*(sum(map(len,late))+1)
    for side,ts in enumerate(late):
        d=len(ts)
        gap=g if side==0 else -g
        ps=prefix(ts)
        solved=np.searchsorted(np.array(ts,dtype=np.int64),cutoff,side='right')
        def cost(k):
            stop=np.minimum(solved,k)
            return ps[stop]+2*budget*(k-stop)
        # Before suffix selection, the hidden part is the entire tail after r.
        whole=cost(d)
        P=[int((gap-(d-r)*hi+whole-cost(r)).max()) for r in range(d+1)]
        assert P==sorted(P)
        def Q(r,h):
            return int((-gap+h*lo-cost(r+h)+cost(r)).max())
        # First crossing P[r] >= Q(r,h), with one-past-the-end sentinel.
        r=d+1
        for h in range(d+1):
            r=min(r,d-h+1)
            while r and P[r-1]>=Q(r-1,h):
                r-=1
            if r>0:best[h]=max(best[h],P[r-1])
            if r+h<=d:best[h]=max(best[h],Q(r,h))
    assert best==sorted(best,reverse=True)
    return best

def keyed(name):
    with (ROOT/'results'/name).open() as f:
        for row in csv.DictReader(f):
            yield tuple(int(row[x]) for x in ('year','i','j')),row

def fixed():
    # Match by keys, never by row position. Counts are for the joint subset only.
    methods=dict(keyed('compare.csv'))
    tab=defaultdict(Counter)
    seen=set()
    for src in ('paired.csv','heldout_exact.csv'):
        for k,row in keyed(src):
            if int(row['initial_signs'])!=0:continue
            assert k not in seen
            seen.add(k)
            x=methods[k] if k[0]<=2024 else row
            a,b,u,t,z=(int(q) for q in (row['peak'],row.get('individual',row.get('separate')),row['reuse'],x['tails'],row['free']))
            assert z==int(x['free']) and u==int(x['reuse']) and min(a,b,u,t)>=z
            v=tab['2021--24' if k[0]<=2024 else str(k[0])]
            v.update(dict(n=1,restricted=min(a,b),reuse=u,tails=t,free=z,
                          strict=int(z<min(a,b)),also=int(z<min(a,b) and t==z),hit=int(t==z)))
    assert len(seen)==318
    with (ROOT/'tables'/'choices.tex').open('w') as out:
        for y,x in tab.items():
            vals=[str(x[k]) for k in 'n restricted reuse tails free strict also'.split()]
            print(y,' & '.join(vals),x['hit'])
            print(' & '.join([y]+[format(int(v),',').replace(',',r'\,') for v in vals])+r' \\',file=out)
    return {k:int(v['tails']) for k,v in keyed('heldout_exact.csv') if int(v['initial_signs'])==0}

def evaluate():
    fixed_cost=fixed()
    base=defaultdict(list)
    for key,row in keyed('costs.csv'):
        base[key+(int(row['c']),)].append({k:int(v) for k,v in row.items()})
    summaries=[]
    found=set()
    with (ROOT/'results/tails_costs.csv').open('w',newline='') as of:
        wr=csv.writer(of)
        wr.writerow('year i j c n m low high kc kI optimum tails'.split())
        for key,_,cols in cases([2025,2026,20260]):
            domain=Domain(cols)
            for c in [60,300]:
                F=max(domain.signs(c*S))
                k=key+(c,)
                if domain.R<=F:
                    assert k not in base
                    continue
                cap=thresholds(cols,30*S,c*S,H,F)
                assert cap[0]==domain.R
                rows=base[k]
                found.add(k)
                n=len(cols[0]);m=len(cap)-1
                assert m==rows[0]['m'] and n==rows[0]['n']
                assert rows[0]['low']==F and rows[-1]['high']==domain.R
                ends=cap[::-1]
                levels=sorted(set(ends+[r['low'] for r in rows]))
                i=0
                hist=Counter()
                safe=0
                one=-1
                for l,u in zip(levels,levels[1:]):
                    while l>=rows[i]['high']:i+=1
                    r=rows[i]
                    assert r['low']<=l<u<=r['high']
                    cost=bisect_right(ends,l)
                    z=r['optimum']
                    assert z<=cost<=m
                    wr.writerow((*k,n,m,l,u,r['kc'],r['kI'],z,cost))
                    hist[cost-z]+=u-l
                    if cost==r['kI']:safe+=u-l
                    if l<=n*S<u:one=cost
                    if k==(2026,9,10,60) and l<=3100000000<u:
                        print('Satsuma',l,u,r['kc'],r['kI'],z,cost)
                        assert (r['kc'],r['kI'],z,cost)==(281,291,291,293)
                width=domain.R-F
                area=sum(g*w for g,w in hist.items())
                assert sum(hist.values())==width
                # Integral of the difference in list sizes, using the independent exact curve.
                assert area==sum((m-r['optimum'])*(r['high']-r['low']) for r in rows)-sum(t-F for t in cap[1:])
                if c==60 and k[0]!=20260:assert one==fixed_cost.get(key,-1)
                summaries.append((*k,n,m,width,hist[0],safe,area,max(hist),one))
    assert len(base)==len(found)==247
    with (ROOT/'results/tails_summary.csv').open('w',newline='') as of:
        wr=csv.writer(of)
        wr.writerow('year i j c n m width exact_width certified_width area max_excess one_second'.split())
        wr.writerows(summaries)
    for y in [2025,2026,20260]:
        for c in [60,300]:
            v=[r for r in summaries if r[0]==y and r[3]==c]
            for sel in [v,[r for r in v if r[-1]>=0]]:
                if sel:
                    print(y,c,len(sel),'exact, certified, excess, always, max',
                          *[fmean(Fraction(r[j],r[6]) for r in sel) for j in (7,8,9)],
                          sum(r[10]==0 for r in sel),max(r[10] for r in sel))
    print('PASS Tails thresholds, fixed comparisons, full-domain areas')
if __name__=='__main__': evaluate()
