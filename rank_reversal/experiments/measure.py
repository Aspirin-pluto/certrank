"""Cross-check area identities, matched cohorts and exact summary denominators."""
from pathlib import Path
import csv,statistics
from collections import Counter,defaultdict
from fractions import Fraction
root=Path(__file__).resolve().parents[1]/'results'
def read(name):
    by=defaultdict(list)
    with (root/(name+'.csv')).open() as f:
        for row in csv.DictReader(f):
            t={k:int(v) for k,v in row.items() if k!='status'}
            by[t['year'],t['i'],t['j'],t.get('c',60)].append(t)
    return by
costs,caps,bands=map(read,['costs','caps','bands'])
with (root/'matched.csv').open() as f:
    matched={(int(r['year']),int(r['i']),int(r['j']),60):r for r in csv.DictReader(f)}
assert len(matched)==280 and all(t['status']!='open' for t in matched.values())
def st(xs):return statistics.fmean(xs)*100
def coverage(batch):
    for key in ('extreme','single','spacing','combined','overlap'):
        vals=[]
        for k in batch:
            rr=bands[k];width=rr[-1]['high']-rr[0]['low']
            top=lambda t:max(t['single'],t['spacing']) if key=='combined' else t[key]
            vals.append(Fraction(sum(top(t)-t['low'] for t in rr),width))
        print(key,st(vals))
    for field in ('extreme','single'):
        print('spacing improves',field,sum(any(r['spacing']>r[field] for r in bands[k]) for k in batch))
    print('whole bands newly certified over extremes',sum(r['spacing']==r['high']>r['extreme'] for k in batch for r in bands[k]))
def atone(k):
    v=bands[k]
    return v[0]['low']<=v[0]['n']*10**6<v[-1]['high']
assert set(matched)=={k for k in bands if k[0]<2025 and k[-1]==60 and atone(k)}
print('Original one-second pairs',len(matched),sum(len(bands[k]) for k in matched),Counter(r['status'] for r in matched.values()))
coverage(matched)
assert set(caps)==set(costs)=={k for k in bands if k[0]>=2025}
for (year,c) in sorted({(k[0],k[-1]) for k in costs}):
    keys=[k for k in costs if k[0]==year and k[-1]==c]
    cnt=Counter()
    aa=[];bb=[]
    for k in keys:
        s=costs[k];width=s[-1]['high']-s[0]['low']
        assert width==bands[k][-1]['high']-bands[k][0]['low']
        for field,bound,store in [('kc','count',aa),('kI','overlap',bb)]:
            area=sum((t['high']-t['low'])*(t['optimum']-t[field]) for t in s)
            assert area==sum(t[bound]-t['exact'] for t in caps[k] if t['h']>0)
            store.append(Fraction(area,width))
        cnt[atone(k),aa[-1]>0]+=1
    print(year,c,'(one-second, fails somewhere)',cnt,'area per pair',statistics.fmean(aa),statistics.fmean(bb))
    coverage(keys)
print('PASS area and matched counts')
