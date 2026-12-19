"""Validate the actual released list by instance key against the corrected 2026 scores, plus three budget conventions."""
from decimal import Decimal
from pathlib import Path
from hashlib import sha256
from collections import Counter
import csv, json, sys
if not __debug__ or len(sys.argv)!=2:
    raise SystemExit('Run python3 check_disclosures.py PATH_TO_RANK_REVERSAL')
base=Path(sys.argv[1])
raw=base/'data/raw/sc2026/scores.csv'
example=base/'examples/Satsuma_1.352.json'
public=base/'examples/checkpoint.json'
for f in (raw, public, example):
    print(f.name, 'SHA-256', sha256(f.read_bytes()).hexdigest())
data=json.loads(example.read_text())
ck=json.loads(public.read_text())
with raw.open(encoding='utf-8',newline='') as file:
    rows=[r for r in csv.DictReader(file) if r['solverid'].endswith('[main]')]
names=sorted({row['solverid'] for row in rows})
all_times={}
def ticks(s):
    v=Decimal(s)*10**6
    assert v==int(v)
    return int(v)
L,H=60_000_001,5_000_000_000
for row in rows:
    name=row['solverid']
    if name not in names[9:11]:continue
    k=(names.index(name),row['instanceid'])
    assert k not in all_times
    all_times[k]=t=ticks(row['score'])
    assert ck[name][k[1]] == (t if t<L else 'late' if t<=H else 'timeout')
late={k for k,t in all_times.items() if L<=t<=H}
assert len(late)==304 and len(all_times)==800
disclosed=set()
for solver in data['disclosures']:
    s=solver['solver_index']
    assert solver['solver']==names[s]
    for r in solver['records']:
        k=s,r['key']
        assert k in late and k not in disclosed and all_times[k]==ticks(r['time_s'])
        disclosed.add(k)
print('Verified disclosed records by solver and original instance key', sorted(Counter(s for s,_ in disclosed).items()))
assert len(disclosed)==257
hidden=late-disclosed
t1,t2=80_740_000,3_519_110_000
def at(w,t,pre=False):
    def cost(k):
        v=all_times[k] if k not in hidden else (H if k[0]==w else L)
        return v if (v<t or v==t and not pre) else 2*t
    return sum((-1 if k[0]==w else 1)*cost(k) for k in all_times)
nine=sorted((k for k in late if k[0]==10 and all_times[k]<t1),key=lambda k:-all_times[k])
other=sorted((k for k in late if k[0]==10 and all_times[k]>=t1),key=all_times.get)
assert hidden==set(other[:45]+nine[6:8])
assert len(nine)==9 and len(other)==148
assert all_times[other[45]]-all_times[other[44]]==9_040_000
print('Exact complement in the released list: solver 10, ranks 7 and 8 plus earliest 45 after p')
print('Cheapest replacement in later group increases loss by 9.04 s, exceeding slack 1.750047 s')
for w,z,a,b,c in [(10,t1,541420000,541419990,460680000),(9,t2,542550047,542550039,-2976559953)]:
    assert (at(w,z,True),at(w,z-1),at(w,z))==(a,b,c)
    entry,=[item for item in data['wins'] if item['winner']==names[w]]
    assert entry['left_limit'] and ticks(entry['event_s'])==z and ticks(entry['budget_s'])==z-1
    assert ticks(Decimal(entry['guaranteed_mean_lead_s'])*400)==b
    assert a>400*1352000 and b>400*1352000 and c<=400*1352000
    print('Solver',w,'guaranteed total lead (us) at left limit, physical budget, event',a,b,c)
hidden.remove(nine[6]);hidden.remove(nine[7]);hidden.add(nine[8])
assert len(hidden)==46
assert (at(10,t1,True),at(9,t2,True))==(639340000,546110046)
assert min(at(10,t1-1),at(9,t2-1))>400*1354000
print('Feasible at 1.354 s, 46 hidden: rank 9 and the same 45. Left-limit totals 639.34 s, 546.110046 s.')
print('PASS')
