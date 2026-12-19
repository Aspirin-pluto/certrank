"""Convert every exact cap to the certificate cost function and check its breakpoints."""
from collections import defaultdict,Counter
from bisect import bisect_right
from fractions import Fraction
import statistics,csv
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'results'
def rows(file):
    with (root/file).open() as f:
        for r in csv.DictReader(f):
            yield tuple(int(r[v]) for v in ('year','i','j','c')), {k:int(v) for k,v in r.items() if k!="hidden"}
caps=defaultdict(list)
for k,r in rows('caps.csv'):caps[k].append(r)
names=['count','overlap','exact']
def cost(k,eta):
    return [first[k]+bisect_right(ends[k][x],eta) for x in names]
ends={};first={};freq=defaultdict(dict);ranges=defaultdict(dict)
with (root/'costs.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow('year i j c n m low high kc kI optimum'.split())
    for k,rs in caps.items():
        y,i,j,c=k;F=rs[0]['F'];R=rs[-1]['count'];m=rs[0]['m'];n=rs[0]['n']
        assert [r['h'] for r in rs]==list(range(len(rs)-1,-1,-1))
        ends[k]={x:[r[x] for r in rs] for x in names}
        assert all(sorted(v)==v and v[0]>=F and v[-1]==R for v in ends[k].values())
        first[k]=m-len(rs)+1
        levels=sorted({F}.union(*ends[k].values()))
        cnt=Counter();relax=Counter()
        for low,high in zip(levels,levels[1:]):
            kc,ki,ks=cost(k,low)
            assert kc<=ki<=ks<=ki+1 and ks<=m
            w.writerow((*k,n,m,low,high,kc,ki,ks))
            cnt[ks-kc]+=high-low;relax[ks-ki]+=high-low
        assert sum(cnt.values())==R-F
        freq[y,c][i,j]={z:Fraction(v,R-F) for z,v in cnt.items()}
        ranges[y,c][i,j]=Fraction(relax[1],R-F)
for k,r in rows('boundary_checks.csv'):
    a,b,d=cost(k,r['theta']-1)
    assert (a,d)==(r['count'],r['optimum'])
for k,r in rows('bands.csv'):
    if k not in caps:continue
    for v in ('low','high','exact','overlap'):
        for eta in (r[v],r[v]-1):
            if r['low']<=eta<r['high']:
                a,b,d=cost(k,eta)
                assert a==r['m']-r['h'] and (a==b)==(eta<r['overlap']) and (a==d)==(eta<r['exact'])
for key,cases in sorted(freq.items()):
    print(key,len(cases),'maximum gaps',dict(Counter(max(q) for q in cases.values())),
        'tight',statistics.fmean(q.get(0,0) for q in cases.values()),
        'integral gaps',sum(bool(z) for z in ranges[key].values()),statistics.fmean(ranges[key].values()))
    print('largest',max((max(q),k) for k,q in cases.items()))
print('PASS cap inversion and independent boundary checks')
