"""Locate unresolved windows by intersecting already computed cost profiles.
No solver is run. All endpoints are total microseconds in the strict-margin
convention [low,high). Run from the supplement root with Python 3.10+.
"""
from pathlib import Path
import csv,sys
from fractions import Fraction
from collections import Counter,defaultdict
from path_summary import selected, thresholds, measures, decimal, ONE, ROOT

def main():
    cl=thresholds()
    widths, counts, fixed=measures(cl)
    cuts={(k,r['kI']):r['split'] for k,r in selected('lp/breaks')}
    windows=[]
    values=defaultdict(Counter)
    # Directly partition every joint domain at LP, path and cost transitions.
    for k,r in selected('results/tails_costs'):
        I,cc,t,z,l,u=(r[x] for x in ('kI','kc','tails','optimum','low','high'))
        w=values[k]
        cut=cuts[k,I]
        d=t-I
        assert d>=0
        p=cl[k][I]['path']
        pts=sorted({l,u}|{x for x in [p,cut] if l<x<u})
        for x,y in zip(pts,pts[1:]):
            b=I-int(x<cut)
            kp=I+int(x>=p)
            assert I<=z<=min(t,kp,b+1)
            w['domain']+=y-x
            w['d0' if d==0 else 'd1' if d==1 else 'd2']+=y-x
            if kp==I:w['certified']+=y-x
            if d>=1 and kp==I:w['shortest_improvement']+=y-x
            if d==0 or kp<t:w['tails_decided']+=y-x
            if I==b==cc==kp-1==t-1:
                w['all_five']+=y-x
                if z<t:w['five_short']+=y-x
                if windows and windows[-1][:4]==[*k,t] and windows[-1][6]==x:
                    row=windows[-1]
                    assert z==t or row[5]==x
                    if z<t:row[5]=y
                    row[6]=y
                else:windows.append([*k,t,x,y if z<t else x,y])
    for k,w in values.items():
        v=widths[k]
        assert w['domain']==v['domain']==sum(w[f'd{x}'] for x in range(3))
        assert w['tails_decided']==v['path_decided']
        assert w['certified']==v['path']
        assert w['shortest_improvement']+w['d0']==w['certified']
    # Independent construction by clipping a current four-way interval
    # [l,u) on the left at the path threshold for h=m-(t-1).
    seen=[]
    for k,r in selected('lp/switches'):
        t,l,u,z=(r[x] for x in ('kT','low','high','cutoff'))
        a=max(l,cl[k][t-1]['path'])
        if a<u:seen.append([*k,t,a,max(a,z),u])
    assert sorted(seen)==sorted(windows)
    assert len(windows)==len({tuple(w[:4]) for w in windows})==712
    assert all(x<=z<u for *_,x,z,u in windows)
    changes=[w for w in windows if w[4]<w[5]<w[6]]
    assert len(changes)==428 and len({tuple(w[:3]) for w in changes})==61
    assert [2026,9,10,258,540420000,541420000,541985023] in changes
    with (ROOT/'results/decision_windows.csv').open('w',newline='') as f:
        wr=csv.writer(f)
        wr.writerow('year i j kT low cutoff high'.split())
        wr.writerows(sorted(windows))
    # Preserve the published CSV category. The one-second filter selects Free
    # pairs, independently of the Fixed protocol with two prescribed timeouts.
    groups=[('Fixed',fixed),('2025',[k for k in cl if k[0]==2025]),
            ('2026',[k for k in cl if k[0]==2026]),('All',list(cl))]
    with (ROOT/'results/decision_rates.csv').open('w',newline='') as f:
        wr=csv.writer(f)
        cols='d0 d1 d2 certified shortest_improvement tails_decided all_five five_short'.split()
        wr.writerow(['sample','pairs']+[c+'_pct' for c in cols]+['windows','mixed','mixed_pairs'])
        for label,keys in groups:
            obs=[r for r in windows if tuple(r[:3]) in keys]
            mix=[r for r in obs if r[4]<r[5]<r[6]]
            avg=lambda name:sum(Fraction(100*values[k][name],values[k]['domain']) for k in keys)/len(keys)
            row=[label,len(keys)]+[decimal(avg(c)) for c in cols]+[len(obs),len(mix),len({tuple(x[:3]) for x in mix})]
            print('Free (1 s)' if label == 'Fixed' else label, *row[1:])
            wr.writerow(row)
    print('PASS interval intersection, independent clipping and paired averages')
if __name__=='__main__':
    if not __debug__:sys.exit('Enable assertions')
    main()
