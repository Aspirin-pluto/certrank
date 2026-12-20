"""Join independently computed lists, budgets and ceilings. Python standard library."""
import csv,collections,statistics
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def read(file):
    with (root/('audit/'+file+'.csv')).open() as f:
        for row in csv.DictReader(f):
            yield {k:(int(v) if v.lstrip('-').isdigit() else v) for k,v in row.items()}
def key(r):
    return tuple(r[k] for k in ['year','i','j','p'])
def table(file,extra=()):
    data={}
    for r in read(file):
        k=(*key(r),*(r[e] for e in extra))
        assert k not in data
        data[k]=r
    return data
D=table('direct_fixed')
B=table('three_blocks',['margin'])
F=table('fragmentation',['h'])
R=table('record_curve',['h'])
assert len(R)==16106 and len(D)==601 and len(B)==1178 and len(F)==1768
for file in ('flexible','local_records'):
    tmp=table(file,['h'])
    assert tmp.keys()==R.keys()
    for k,r in tmp.items(): R[k].update(r)
G=collections.defaultdict(list)
for r in R.values():
    k=key(r)
    assert r['h']==len(G[k])
    assert r['k']==r['m']-r['h'] and r['blocks']<=r['two']<=r['local']<=r['exact']<=r['upper']
    if G[k]:
        last=G[k][-1]
        assert r['upper']<=min(last['path'],last['window']) and r['two']<=last['two']
    G[k].append(r)
    if k[0] in (2025,2026):
        a=F[(*k,r['h'])]
        assert a['exact']==r['exact'] and a['k']==r['k'] and (a['segments']<=2)==(r['two']==r['exact'])
        r['segments']=a['segments']
assert set(k for k in G if k[0]!=20260)==D.keys()
for k,d in D.items():
    z=G[k]
    assert d['exact1']==z[-1]['k']
    for margin in (1,2):
        for nm in ('exact','blocks'):
            ans=min((r['k'] for r in z if r[nm]>margin*r['n']*10**6),default=-1)
            assert ans==d[nm+str(margin)]
        if d['exact'+str(margin)]>=0:
            b=B[(*k,margin)]
            o=next(r for r in z if r['k']==b['exact'])
            assert b['exact']==d['exact'+str(margin)]
            assert (b['min_blocks']<=2)==(o['two']>margin*400000000)
def counts(xs):
    return sorted(collections.Counter(xs).items())
def show(g):
    for name in ['blocks','swap','two','local','window','path','exact','upper']:
        vals=[(r['exact']-r[name])/(r['n']*1000000) for r in g]
        passed=[sum(r[name]>z*r['n']*1000000 for r in g) for z in (1,2)]
        print(name,'shortfalls',sum(z>0 for z in vals),'max',round(max(vals),9),'mean',round(statistics.mean(vals),8),'median',round(statistics.median(vals),9),'pass',*passed)
    if 'segments' in g[0]:
        print('segments',counts(r['segments'] for r in g))
        print('over three,over four (unique pairs)',*[len({key(r)[:3] for r in g if r['segments']>d}) for d in [3,4]])
        print('over three,over four (tasks)',*[len({key(r) for r in g if r['segments']>d}) for d in [3,4]])
for years in [(2025,2026),range(2021,2025),(20260,)]:
    vals=[z for k,z in G.items() if k[0] in years]
    for label,g in [('K1',[z[-1] for z in vals]),('ALL',[r for z in vals for r in z])]:
        print(years,label,len(g));show(g)
    for t in [1,2]:
        print('blocks',t,counts(v['min_blocks'] for k,v in B.items() if k[0] in years and k[-1]==t))
print('PASS direct minima, block counts, score ranges and score inequalities.')
