"""Score the two-early-solve profiles and one-record decisions.

Use C, I, P, T and the LP break to select the intervals. Exact values
enter only as an external check and to classify reference changes.
"""
import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from path_summary import ROOT, selected

RESULTS=ROOT/'results'


def study(mode, new):
    anchor=mode=='Horizon'
    refs=defaultdict(dict)
    for key,r in selected('results/anchor_caps' if anchor else 'results/caps'):
        h=r['h']
        obs=new.pop((mode,key,h))
        assert r['count']==obs['count']
        refs[key][h]={**r,**obs}
    if not anchor:
        for key,r in selected('results/path_caps'):
            refs[key][r['h']]['path']=r['path']
        for key,r in selected('results/tails_costs'):
            h=r['m']-r['tails']
            if 'tails' in refs[key][h]:assert refs[key][h]['tails']==r['low']
            refs[key][h]['tails']=r['high']
        for rows in refs.values():
            t=rows[0]['F']
            for h in reversed(sorted(rows)):
                t=rows[h].setdefault('tails',t)
    assert len(refs)==(108 if anchor else 102)
    lp={(k,r['kI']):r for k,r in selected('lp/anchor_breaks' if anchor else 'lp/breaks')}
    for key,rows in refs.items():
        m,F,R=map(rows[0].get,('m','F','count'))
        # Every omitted tail of the profile is clipped at F.
        assert set(rows)==set(range(len(rows)))
        for h in range(len(rows),m+2):
            rows[h]=dict.fromkeys('count tails path overlap two exceptional raw exact'.split(),F)
        assert rows[0]['two']==rows[0]['tails']==R and rows[m]['tails']==F
        for h in range(1,m+1):
            r=rows[h]
            t,prev=r['tails'],rows[h-1]['tails']
            P,I,C,Q,X,D=map(r.get,('path','overlap','count','two','exceptional','raw'))
            assert F<=t<=prev and F<=P<=I<=C and F<=Q<=C and F<=X<=C and F<=D<=C
            assert rows[h+1]['overlap']<=P and I<=rows[h-1]['path']
            assert Q<=rows[h-1]['two']
            # Tails has cost m-h+1 throughout [t,prev). No reference labels used.
            low=high=F
            if I>rows[h+1]['overlap']:
                br=lp[key,m-h]
                assert (br['low'],br['high'])==(rows[h+1]['overlap'],I)
                low=max(t,P,rows[h+1]['count'],br['split'])
                high=min(prev,I)
            # Reference check on every h, not just selected intervals.
            Z=r['exact']
            assert max(t,P,Q)<=Z<=min(I,max(Q,X),max(Q,D))
            if t<prev:
                yield (key,h,m,R-F,t,prev,P,I,C,Q,X,D,Z,low,high)


def analyse(mode, records):
    widths=defaultdict(Counter)
    cases=[]
    for key,h,m,domain,t,prev,P,I,C,Q,X,D,Z,low,high in records:
        w=widths[key]
        def length(a,b):
            return max(0,min(b,prev)-max(a,t))
        w['domain']+=prev-t
        w['count']+=length(C,prev)
        w['shorter']+=length(t,Q)
        w['optimal']+=length(max(Q,X),prev)
        w['raw']+=prev-t-length(Q,D)
        w['decided']+=prev-t-length(Q,X)
        w['path_open']+=length(P,I)
        w['both_open']+=length(max(P,Q),min(I,X))
        w['true_shorter']+=length(t,Z)
        w['true_optimal']+=length(Z,prev)
        assert w['shorter']<=w['true_shorter'] and w['optimal']<=w['true_optimal']
        assert w['domain']<=domain
        if low>=high:continue
        def clip(v):return min(high,max(low,v))
        short=clip(Q)
        limit=max(short,clip(X))
        raw=max(short,clip(D))
        z=clip(Z)
        assert short<=z<=limit and z<=raw
        w['strict']+=high-low
        w['resolved']+=high-low-(limit-short)
        w['control']+=high-low-(raw-short)
        w['strict_shorter']+=short-low
        w['strict_optimal']+=high-limit
        cases.append((mode,*key,h,m-h,low,high,Q,X,D,short,limit,raw,z,domain))
    assert all(widths[k]['domain']==d for k,_,_,d,*_ in records)
    assert all(w['decided']==w['shorter']+w['optimal'] for w in widths.values())
    if mode=='Free':
        old=[(*k,r['kT']-1,r['low'],r['high'],r['cutoff']) for k,r in selected('results/decision_windows')]
        assert sorted(old)==sorted((*x[1:4],x[5],x[6],x[7],x[14]) for x in cases)
    for y in [2025,2026,None]:
        rows=[row for row in cases if y is None or row[1]==y]
        ws=[w for k,w in widths.items() if y is None or k[0]==y]
        def mean(col):
            return sum(Fraction(w[col],w['domain']) for w in ws)/len(ws)
        def pct(x):return f'{float(100*x):.6f}'
        closed=[r for r in rows if r[11]==r[12]]
        print(mode,y or 'All',len(ws),'domains')
        for cols in [('count','shorter','optimal','raw','decided','path_open','both_open','strict'),('resolved','control','strict_shorter','strict_optimal')]:
            print(' ',*['%s=%s%%'%(name,pct(mean(name)/(mean('strict') if cols[0]=='resolved' else 1))) for name in cols])
        print('  intervals',len(rows),'interior changes',sum(x[6]<x[14]<x[7] for x in rows),
              'closed',len(closed),'of which internal',sum(x[6]<x[14]<x[7] for x in closed),
              'all-shortest',sum(x[6]==x[14] for x in closed),
              'control closed',sum(x[11]==x[13] for x in rows),
              'pre-certified',sum(x[9]<=x[6] for x in rows),
              'control pre-certified',sum(x[10]<=x[6] for x in rows))
        if y is None:
            assert (len(rows),len(closed))==((616,343) if mode=='Horizon' else (712,414))
            assert all(not x[6]<=400000000<x[7] for x in rows)
    return cases


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,default=RESULTS/'two_early.csv')
    ap.add_argument('--csv',type=Path,default=RESULTS/'two_windows.csv')
    args=ap.parse_args()
    data={}
    with args.input.open(newline='') as stream:
        for row in csv.DictReader(stream):
            mode=row.pop('mode')
            key=tuple(int(row[x]) for x in ('year','i','j'))
            tag=(mode,key,int(row['h']))
            assert tag not in data
            data[tag]={k:int(v) for k,v in row.items()}
    with args.csv.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('mode year i j h kI low high two exceptional raw shorter_to optimal_from raw_optimal_from reference domain'.split())
        for mode in ('Horizon','Free'):
            w.writerows(analyse(mode,list(study(mode,data))))
    assert not data
    print('PASS all sizes, threshold bounds, interval memberships and aggregate checks')


if __name__=='__main__':
    if not __debug__:raise SystemExit('Keep Python assertions enabled.')
    main()
