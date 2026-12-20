"""Rebuild every headline comparison. Python standard library only."""
import csv
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
from statistics import median
root=Path(__file__).resolve().parents[1]
def read(stem):
    with (root/(stem+'.csv')).open(newline='') as f:
        for r in csv.DictReader(f):
            yield {k:int(v) if v and v.lstrip('-').isdigit() else v for k,v in r.items()}
def key(r):return r['year'],r['i'],r['j']
def fixed(r):return (*key(r),r['p'],r['ell'])
def pkey(r):return (*key(r),r['p_s'])
def index(rows,idx):
    cells={}
    for r in rows:
        k=idx(r)
        assert k not in cells
        cells[k]=r
    return cells

comb=index([r for r in read('audit/endpoint') if r['reversal'] and r['c']==60 and r['year']<=2026],key)
arch=index(read('results/anchor_reference'),key)
for k,r in arch.items():
    assert comb[k]['k_H']==r['exact'] and comb[k]['tails_H']==r['tails']
for y1,y2 in ((2021,2024),(2025,2026)):
    panel=[r for k,r in comb.items() if y1<=k[0]<=y2]
    for group in (panel,[r for r in panel if not r['early_public'] and not r['public_H']]):
        print('endpoints',y1,len(group),'changed',sum(r['delta']>0 for r in group),'records',sum(r['delta'] for r in group),'cost at H',sum(r['k_H'] for r in group))
    if y1==2021:
        src=read('results/min_total_dev')
    else:
        caps=index(read('results/anchor_caps'),lambda r:(*key(r),r['h']))
        src=(dict(caps[(*key(r),r['h'])],minimum_total=r['minimum_total']) for r in read('results/min_total') if r['mode']=='Horizon')
    d=defaultdict(list)
    for r in src:
        d[key(r)].append(r)
    g=miss=mrows=ws=0
    mass=Fraction(0)
    for k,rs in d.items():
        a=rs[0]['F'];b=rs[0]['R']
        assert rs[0]['exact']==b and a<b
        intervals=sorted((r['minimum_total'],r['exact']) for r in rs if r['exact']>r['minimum_total'])
        mrows+=len(intervals)
        g+=int(bool(intervals))
        z=a;gap=0
        for low,hi in intervals:
            gap+=max(0,hi-max(low,z));z=max(hi,z)
        mass+=Fraction(gap,b-a)
        if a<=400000000<b:
            ws+=1
            E=comb[k]
            assert not E['early_public'] and not E['public_H']
            def length(col):return E['m']-max(r['h'] for r in rs if r[col]>400000000)
            assert length('exact')==E['k_H'] and length('tails')==E['tails_H']
            n=length('minimum_total')-E['k_H']
            assert 0<=n<=1
            miss+=int(n>0)
    print('domain',y1,len(d),g,'rows',sum(map(len,d.values())),mrows,'width %',float(mass*100/len(d)),'joint/miss',ws,miss)
    assert (len(d),g,mrows,ws,miss)==((1200,83,248,586,3) if y1==2021 else (108,11,23,60,0))
blocks=index(read('audit/blocks'),fixed)
data=index(read('audit/fixed_losses'),fixed)
assert data.keys()==blocks.keys()
for k,r in data.items():
    b=blocks[k]
    assert r['exact']<=b['blocks']<=r['block']<=r['m'] and b['A_size']+b['B_size']==r['m']-b['blocks']
    r['dual']=b['blocks']; r['portfolio']=min(r['dual'],r['reuse'])
def totals(rows,field):
    gaps=[r[field]-r['exact'] for r in rows]
    return len(gaps),sum(q>0 for q in gaps),sum(gaps),max(gaps),median(gaps)
for yrs in (range(2021,2025),[2025,2026],[20260]):
    for c in ([60000001] if 2021 in yrs else [60000001,60010000,300000001]):
        group=[r for r in data.values() if r['year'] in yrs and r['ell']==c]
        print('preset',yrs[0],c,'N affected excess max median',totals(group,'portfolio'),'exact',sum(r['exact'] for r in group),'least excess',sum(r['least']-r['exact'] for r in group))
        if c==60000001:
            for p in (1000,2500):
                g=[r for r in group if r['p']==p]
                print(' ',p,totals(g,'portfolio'),sum(r['exact'] for r in g))
P=index([r for r in read('results/preset') if r['exact']>=0],pkey)
assert len(P)==72 and len({k[:3] for k in P})==49
for k,r in P.items():
    u=data[(*k,60000001)]
    assert all(r[x]==u[x] for x in ['reuse','block','exact'])
    assert r['initial_signs']==0 and r['free']<=r['horizon']<=r['exact']
    r.update(portfolio=u['portfolio'],dual=u['dual'])
print('fixed 72',[(x,totals(list(P.values()),x)) for x in ('tails','best_simple','dual','portfolio')])
for p in (1000,2500):
    g=[r for r in P.values() if r['p_s']==p]
    gg=[r for r in g if not r['horizon_public']]
    print('joint-matched p',p,len(gg),'tails misses fixed, H',sum(r['exact']<r['tails'] for r in gg),sum(arch[key(r)]['exact']<arch[key(r)]['tails'] for r in gg),'portfolio',totals(gg,'portfolio'))
    print('median extra exact over H',median(r['exact']-r['horizon'] for r in g))
D=list(read('audit/block_score'))
assert len(D)==132
for group in ([r for r in D if not r['preset_s']],[r for r in D if r['preset_s']]):
    for subset in (group,[r for r in group if r['tails_optimal']]):
        print('equal budget',len(subset),sum(r['diff']>0 for r in subset),'over 1s gain',sum(r['diff']>=400000000 for r in subset),'2s flips',sum(r['both_blocks']<=800000000<r['exact'] for r in subset),'median gain',median(r['diff'] for r in subset)/400000000)
tick=list(read('sensitivity/cents'))
assert len(tick)==22365 and all(r['oldexact']>=0 for r in tick)
print('centisecond',sum(10000*r['exact']!=r['oldexact'] for r in tick),max(abs(10000*r['exact']-r['oldexact']) for r in tick)/400e6,'s max, max depth',max(r['depth'] for r in tick))
for name in ['horizon','free']:
    g=[r for r in read('sensitivity/integer') if r[name+'_continuous']>=0]
    assert all(r[name+'_integer']>=r[name+'_continuous'] for r in g)
    print(name,'whole seconds',len(g),sum(r[name+'_integer']>r[name+'_continuous'] for r in g))
    q=[r for r in read('sensitivity/rounding') if r['mode'].lower()==name]
    print(name,'rounding',len(q),sum(r['fixed'] for r in q),sum(r['retimed'] for r in q),sum(r['robust']==r['nominal'] for r in q))
B=index(D,lambda r:(*key(r),r['preset_s']))
R=list(read('audit/path_budget'))
assert len(R)==len(B)==132
for r in R:
    assert B[(*key(r),r['preset_s'])]=={k:v for k,v in r.items() if k!='path'} and r['path']<=r['exact']
G=[r for r in R if r['preset_s']]
assert len(G)==72
flips=[r for r in G if r['both_blocks']<=800000000<r['exact']]
assert len(flips)==5 and all(r['path']>800000000 for r in flips)
improvement=[r['exact']-r['path'] for r in G]
assert sum(r['path']>r['both_blocks'] for r in G)==52 and sum(t>0 for t in improvement)==35
assert median(improvement)==0 and max(improvement)==44719992
assert sum(r['exact']>r['both_blocks'] for r in G)==53
assert len({key(r) for r in G if r['exact']>r['both_blocks']})==34
assert len({key(r) for r in G if r['exact']>800000000>=r['both_blocks']})==5
assert sum(r['tails_optimal'] for r in flips)==3
print('PASS Path above blocks 52/72, including all 5 two-second flips. Further improvements',sum(t>0 for t in improvement),'max in s',max(improvement)/4e8)
print('PASS numerical joins, reference lengths, interval unions and cohort checks')
