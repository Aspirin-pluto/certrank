"""Average widths over all nonempty anchored domains. Run after anchor_lp.py."""
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
import csv
from bisect import bisect_right

ROOT=Path(__file__).resolve().parents[1]
METHODS=('Count','Count+LP','Quotas+LP','Basic','Path')


def data(name,fields):
    with (ROOT/name).open(newline='') as stream:
        for row in csv.DictReader(stream):
            key=tuple(int(row[x]) for x in ('year','i','j'))
            yield key,tuple(int(row[x]) for x in fields.split())


def summarise():
    cuts = {(k,I):(l,u,cut) for k,(I,l,u,cut) in data('lp/anchor_breaks.csv','kI low high split')}
    points = defaultdict(dict)
    for k,(m,h,F,R,c,I,e,p,t) in data('results/anchor_caps.csv','m h F R count overlap basic path tails'):
        points[k][m-h]=(c,I,e,p,t,F,R)
    predicted = {}
    for key,rows in points.items():
        first=min(rows)
        F,R=rows[first][-2:]
        levels=[list(x) for x in zip(*(rows[k][:5] for k in sorted(rows)))]
        assert all(levels[j]==sorted(levels[j]) for j in (0,1,3,4))
        grid={F,R}.union(*levels)
        for j,I in enumerate(levels[1]):
            lo = levels[1][j-1] if j else F
            if lo<I:
                l,u,cut=cuts[key,first+j]
                assert lo==l<=cut<=I==u
                grid.add(cut)
        grid=sorted(grid)
        assert (grid[0],grid[-1])==(F,R)
        pred=[]
        for l,u in zip(grid,grid[1:]):
            kc,I,t = (first+bisect_right(levels[x],l) for x in (0,1,4))
            b=I-int(l<cuts[key,I][2])
            L=max(kc,b)
            basic,path=rows[I][2:4]
            bounds=[(kc,t),(L,min(t,b+1)),(I,min(t,b+1)),
                    (I,min(t,I+int(l>=basic))),(I,min(t,I+int(l>=path)))]
            pred.append((l,u,b,L,t,bounds))
        predicted[key]=pred

    # Check only after construction. Endpoints of Z are not test inputs.
    exact=defaultdict(dict)
    for k,(m,h,z) in data('results/anchor_caps.csv','m h exact'):
        exact[k][m-h]=z
    observed=dict(data('results/anchor_widths.csv','count_tight quota_tight basic path tail_opt tail_proven tail_decided domain'))
    assert set(observed)==set(predicted)==set(exact) and len(predicted)==108
    widths={}
    for key,profile in predicted.items():
        levels=[exact[key][k] for k in sorted(exact[key])]
        offset=min(exact[key])
        assert sorted(levels)==levels
        d=Counter()
        for lo,hi,b,L,t,bounds in profile:
            hits=sorted({lo,hi}.union(x for x in levels if lo<x<hi))
            for l,u in zip(hits,hits[1:]):
                opt=offset+bisect_right(levels,l)
                kc,I=bounds[0][0],bounds[2][0]
                assert L<=I<=opt<=min(t,b+1)
                d['domain']+=u-l
                for name,value in zip(('count','lp','max','quota','tails'),(kc,b,L,I,t)):
                    d[name]+=(u-l)*(value==opt)
                for name,(low,high) in zip(METHODS,bounds):
                    assert low<=opt<=high<=t
                    result='optimal' if low==t else 'shorter' if high<t else 'open'
                    d[name,result]+=u-l
                    if result=='open':
                        d[name,'open_optimal' if t==opt else 'open_shorter']+=u-l
                    d[name,'exact_size']+=(u-l)*(low==high)
        c,I,basic,path,t,proved,decided,total=observed[key]
        assert (c,I,t,total)==(d['count'],d['quota'],d['tails'],d['domain'])
        assert d['Basic','exact_size']==basic and d['Path','exact_size']==path
        assert proved==d['Path','optimal'] and decided==total-d['Path','open']
        widths[key]=d
    return widths


def show(x):
    a,b=divmod(round(x*10**8),10**8)
    return f'{a}.{b:08d}'


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    widths=summarise()
    with (ROOT/'results/anchor_lp.csv').open('w',newline='') as out, \
         (ROOT/'results/anchor_decisions.csv').open('w',newline='') as dec:
        fields=('count','lp','max','quota','tails')
        vals=('optimal','shorter','open','open_optimal','open_shorter','exact_size')
        a,b=csv.writer(out),csv.writer(dec)
        a.writerow(['group','pairs']+[x+'_tight_pct' for x in fields]+['quota_improves_pairs'])
        b.writerow(['group','pairs','method']+[x+'_pct' for x in vals]+['open_pairs'])
        for year in (2025,2026,'All'):
            group=[d for k,d in widths.items() if year=='All' or year==k[0]]
            def avg(key):
                return sum(Fraction(100*d[key],d['domain']) for d in group)/len(group)
            row=[year,len(group)]+[show(avg(x)) for x in fields]+[sum(d['quota']>d['max'] for d in group)]
            print(*row)
            a.writerow(row)
            for name in METHODS:
                metrics=[avg((name,x)) for x in vals]
                assert sum(metrics[:3])==100 and sum(metrics[3:5])==metrics[2]
                row=[year,len(group),name]+[show(x) for x in metrics]+[sum(d[name,'open']>0 for d in group)]
                print(*row)
                b.writerow(row)


if __name__=='__main__':
    main()
