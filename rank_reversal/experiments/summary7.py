"""Summarise the fixed-margin control and whole intervals with one vote per pair."""
import csv,json,statistics
from pathlib import Path
from collections import defaultdict
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1]
def rows(p):
    with (ROOT/p).open() as f:yield from csv.DictReader(f)
def key(r):return tuple(int(r[k]) for k in ('year','i','j'))
def read(file):return {key(r):r for r in rows(file)}
groups={'2021--24':range(2021,2025),'2025':[2025],'2026':[2026],r'2026$^*$':[20260]}
domain=read('results/domains.csv')
fixed={**read('results/intervals.csv'),**read('results/frozen_pairs.csv')}
opt={**read('par2/results/pairs.csv'),**read('results/heldout_exact.csv')}
for r in map(json.loads,(ROOT/'results/heldout_filtered.jsonl').read_text().splitlines()):opt[key(r)]=r
by=defaultdict(list)
for r in rows('results/bands.csv'):
    d={k:int(v) for k,v in r.items()}
    d['union']=max(d['single'],d['spacing'])
    assert d['low']<=d['extreme']<=min(d['single'],d['spacing'])<=d['union']<=d['overlap']<=d['high']
    if d['year']>=2025:assert d['union']<=d['exact']<=d['overlap']
    by[key(r),d['c']].append(d)
def emit(name,data):
    (ROOT/'tables'/name).write_text(''.join(' & '.join(map(str,r))+r' \\'+'\n' for r in data))
a=[];b=[];report=[]
for label,ys in groups.items():
    keys=[k for k in domain if k[0] in ys]
    rev=[k for k in keys if int(domain[k]['R'])>int(domain[k]['n'])*10**6]
    assert set(rev)=={k for k in opt if k[0] in ys}
    joint=[k for k in rev if int(domain[k]['F60'])<=int(domain[k]['n'])*10**6]
    assert set(joint)=={k for k in fixed if k[0] in ys}
    cnt=defaultdict(int)
    for k in joint:
        eta=int(domain[k]['n'])*10**6
        d,=[t for t in by[k,60] if t['low']<=eta<t['high']]
        assert d['m']-d['h']==int(fixed[k]['bound'])==int(opt[k]['free'])
        assert (eta<d['extreme'])==(fixed[k]['stage'] in ['middle','extreme'])
        assert (eta<d['spacing'])==(fixed[k]['stage']!='unknown')
        if k[0]>=2025:assert eta<d['exact']
        for t in ['extreme','single','spacing']:cnt[t]+=eta<d[t]
    a.append([label,len(keys),len(rev),len(joint),cnt['extreme'],cnt['single'],cnt['spacing'],sum(int(opt[k]['free']) for k in joint)])
    print(a[-1])
    for c in [60,300]:
        dom=[k for k in keys if int(domain[k]['F'+str(c)])<int(domain[k]['R'])]
        assert set(dom)=={k for k,t in by if t==c and k[0] in ys}
        ratios=defaultdict(list);n=0
        for k in dom:
            F=int(domain[k]['F'+str(c)]);R=int(domain[k]['R'])
            data=by[k,c];n+=len(data)
            assert data[0]['low']==F and data[-1]['high']==R and all(t['high']==u['low'] and t['h']>u['h'] for t,u in zip(data,data[1:]))
            for field in ('extreme','single','spacing','union','overlap','exact'):
                if field=='exact' and k[0]<2025:continue
                ratios[field].append(Fraction(sum(t[field]-t['low'] for t in data),R-F))
        def mean(x):return '%.2f'%(statistics.fmean(ratios[x])*100) if ratios[x] else '--'
        def gain(x,y):return sum(t>u for t,u in zip(ratios[x],ratios[y]))
        def fail(x):return sum(q<1 for q in ratios[x]) if ratios[x] else '--'
        b.append([label,c,len(dom),n,mean('extreme'),mean('single'),mean('union'),mean('exact'),fail('exact')])
        print(b[-1], 'spacing',mean('spacing'),'gains',gain('spacing','extreme'),gain('union','single'),'overlap',mean('overlap'),fail('overlap'))
        report.append(b[-1]+[mean('spacing'),gain('spacing','extreme'),gain('union','single'),mean('overlap'),fail('overlap')])
emit('later.tex',a)
emit('bands.tex',b[::2]+b[1::2])
with (ROOT/'results/coverage.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow('edition c pairs bands end one combined exact fail spacing adds_end adds_one overlap below'.split());w.writerows(report)
