"""Join predictions to independent local classifications and only then to Free.

Run after intervals.py, four_audit.py and the reference computations.
The C++ census uses a second raw archive reader and reconstructs the
maximising triples without any bounds from the predictions or incumbents.
"""
import csv,json,sys
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'par2'))
from check_witnesses import C,H,START,T,DEN,read

def load(name):
    with (ROOT/'results'/name).open() as f:
        return [{k:(v if k in ('method','stage') else int(v)) for k,v in row.items()}
                for row in csv.DictReader(f)]

def key(row):return tuple(row[s] for s in ('year','i','j'))
def idx(row):return key(row)+tuple(row[s] for s in ('first','p','left_p','q','left_q','e'))
summ={key(z):z for z in load('intervals.csv')}
sites=load('interval_sites.csv')
check=load('four_audit.csv')
byindex={idx(z):z for z in check}
assert len(sites)==len(check)==len(byindex)==len(set(map(idx,sites)))==3059
block=defaultdict(list)
for z in load('interval_blocks.csv'):block[idx(z)].append(z)
classes=['middle','extreme','spacing','unknown','excluded']
map_stage={'middle':'middle','only_late_a':'extreme','endpoint':'extreme',
           'spacing':'spacing','open':'unknown','excluded':'excluded'}
sitelevel={}
width_sites=set()
bypair=defaultdict(list)
for r in sites:
    u=idx(r);b=byindex[u]
    assert r['h']==b['h'] and r['stage']==map_stage[b['stage']]
    for k in classes:
        assert r['n_'+k]==sum(b['n_'+g] for g in map_stage if map_stage[g]==k)
    if r['stage']=='unknown':
        assert len(block[u])==b['enumerated']==b['n_open']
        assert sum(z['passing']>0 for z in block[u])==b['feasible']
    k=u[:-1];sitelevel[k]=min(sitelevel.get(k,9),classes.index(r['stage']))
    if r['n_width']:width_sites.add(k)
    bypair[key(r)].append(r)
assert sum(r['splits'] for r in check)==96853
assert len(sitelevel)==3037 and len(width_sites)==3020
assert len(block)==9 and sum(any(r['passing'] for r in t) for t in block.values())==6
assert sum(len(t) for t in block.values())==10
assert sum(r['allocations'] for t in block.values() for r in t)==8480
print('Site-level classifications',Counter(classes[z] for z in sitelevel.values()))
print('Comparisons with one or more width certificates',sum(z['width_any'] for z in summ.values()))
print('Comparisons with every surviving site pair certified',sum(z['all_sites'] for z in summ.values()))
with (ROOT/'results/interval_witnesses.jsonl').open() as f:
    evidence={key(z):z for z in map(json.loads,f)}
assert len(evidence)==len(summ)==280
for pair,names,cols in read(ROOT):
    if pair not in summ:continue
    w=evidence[pair];s=summ[pair];r=bypair[pair][s['selected']]
    assert w['k']==s['bound'] and w['stage']==s['stage']==r['stage']
    assert w['first']==r['first'] and r['e']==w['e']
    assert w['p801']==r['p']*DEN-r['left_p'] and w['q801']==r['q']*DEN-r['left_q']
    assert START*DEN<=w['p801']<w['q801']<=H*DEN
    assert r['L']<=w['sum_early']<=r['U']
    late={2*i+z:t for z,c in enumerate(cols) for i,t in enumerate(c) if C<t<=H}
    shown=set(w['disclosed'])
    assert shown<=late.keys() and len(shown)==len(w['disclosed'])==w['k']
    counts=[0]*4;val=0
    for a in late.keys()-shown:
        early=late[a]*DEN<=w['p801']
        first=a%2==w['first']
        counts[2*(not early)+(not first)]+=1
        if early:val+=2*r['p']-late[a] if first else late[a]-C-1
    assert counts==w['quota']==[r[z] for z in ('na','nb','la','lb')]
    assert val==w['sum_early']
    for s,budget in [(w['first'],w['p801']),(1-w['first'],w['q801'])]:
        def score(z):
            total=0
            for i,t in enumerate(cols[z]):
                if 2*i+z in late and 2*i+z not in shown:t=H if z==s else C+1
                total+=t*DEN if t*DEN<=budget else 2*budget
            return total
        assert score(1-s)-score(s)>T*DEN
    del evidence[pair]
assert not evidence
print('Replayed 560 strict wins at ordinary budgets.')
ref={key(z):z for z in load('construct.csv')}
with (ROOT/'par2/results/witnesses.jsonl').open() as f:
    truth={key(z):z['free']['k'] for z in map(json.loads,f)}
methods=Counter()
for k,r in summ.items():
    assert r['bound']==truth[k]==ref[k]['lower']==ref[k]['optimum']
    methods[r['stage'],ref[k]['method']]+=1
print('Post hoc match against Free and quota-fill results',len(summ),methods)
assert sum(r['bound'] for r in summ.values())==88249
assert methods['extreme','greedy']==7 and methods['spacing','greedy']==5
with (ROOT/'tables/intervals.tex').open('w') as f:
    for y in [2021,2022,2023,2024,None]:
        z=[r for r in summ.values() if not y or r['year']==y]
        c=Counter(r['stage'] for r in z)
        vals=[str(y or 'All'),str(len(z)),str(c['middle']),str(c['extreme']),str(c['spacing']),
              str(sum(r['width_any'] for r in z)),str(sum(r['all_sites'] for r in z))]
        print(' & '.join(vals)+r'\\',file=f)
print('PASS two-class bound, four-way intervals, block allocations and optimality')

with (ROOT/'tables/spacing.tex').open('w') as f:
    for k,s in sorted(summ.items()):
        if s['stage']!='spacing':continue
        r=bypair[k][s['selected']]
        assert r['nb']==r['lb']==0 and r['width']
        label = f"{k[0]} ({k[1]}, {k[2]})"
        vals=[label,str(r['h']),str(r['na']),str(r['la']),str(r['U']-r['L']+1),str(r['delta'])]
        print(' & '.join(vals)+chr(92)*2,file=f)
