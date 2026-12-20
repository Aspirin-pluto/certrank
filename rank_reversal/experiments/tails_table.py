"""Summarise equal-pair coverage and certify the numbers used in the text."""
import csv
from collections import Counter,defaultdict
from fractions import Fraction
from statistics import fmean
from pathlib import Path

if not __debug__:
    raise SystemExit('Enable Python assertions.')

root=Path(__file__).resolve().parents[1]
def rows(name):
    with (root/('results/'+name+'.csv')).open() as f:
        for r in csv.DictReader(f):
            k=tuple(int(r[z]) for z in ('year','i','j'))
            if k[0]<20260:yield k,r
r5=dict(rows('compare'))
later={k:x for k,x in rows('heldout_exact') if x['initial_signs']=='0'}
for a,d,expected in [('intervals',r5,218),('frozen_pairs',later,31)]:
    middle={k for k,r in rows(a) if r['stage']=='middle'}
    assert len(middle)==expected and all(d[k]['free']==d[k]['tails'] for k in middle)
    print('Middle solves:',a,len(middle))
profiles=defaultdict(list)
for k,r in rows('tails_costs'):
    if int(r['c'])==60:profiles[k].append({a:int(b) for a,b in r.items()})
assert len(profiles)==102
assert set(later)=={k for k,x in profiles.items() if x[0]['low']<=400000000<x[-1]['high']}
assert sum(x['tails']==x['free'] for x in later.values())==35
assert len(later)==38
bad={z:{k for k in later if any(r[z]!=r['optimum'] for r in profiles[k])} for z in ('tails','kc')}
assert len(bad['tails'])==26 and bad['kc']==bad['tails']
def coverage(k,z):
    rows=profiles[k]
    return Fraction(sum(r['high']-r['low'] for r in rows if r['tails']==r[z]),rows[-1]['high']-rows[0]['low'])
for z,val in [('optimum','81.25'),('kI','81.15')]:
    assert f'{100*fmean(coverage(k,z) for k in later):.2f}'==val
with (root/'tables/tails.tex').open('w') as f:
    for keep in (True,False):
        for y in (2025,2026):
            obs=[]
            for k,x in profiles.items():
                if k[0]!=y or keep and k not in later:continue
                width=x[-1]['high']-x[0]['low']
                def measure(fn):return Fraction(sum(fn(r)*(r['high']-r['low']) for r in x),width)
                def gap(r):return r['tails']-r['optimum']
                obs.append([measure(lambda r:r['tails']==r[z]) for z in ['kc','kI','optimum']]+[measure(gap),max(map(gap,x))])
            vals=list(zip(*obs))
            assert sum(g==0 for g in vals[4])=={(True,2025):9,(True,2026):3,(False,2025):17,(False,2026):4}[keep,y]
            line=['Free (1 s)' if keep else 'All',str(y),str(len(obs))]+[f'{100*fmean(v):.2f}' for v in vals[:3]]+[f'{fmean(vals[3]):.2f}',str(max(vals[4]))]
            print(' & '.join(line)+r' \\',file=f)
        if keep:print(r'\midrule',file=f)
print('PASS Tails performance table')
