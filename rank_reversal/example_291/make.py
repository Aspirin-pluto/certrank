"""Curator-side export and independent exclusion checks, Python standard library."""
from pathlib import Path
from itertools import accumulate
from decimal import Decimal
import csv,json
from read import verify

if not __debug__:
    raise SystemExit('Enable Python assertions.')
here=Path(__file__).resolve().parent
root=here.parent
S=1000000; H=5000*S; P=2500*S; c=60*S; ell=c+1
rows=[r for r in csv.DictReader((root/'data/raw/sc2026/scores.csv').open()) if r['solverid'].endswith('[main]')]
names=sorted({r['solverid'] for r in rows})
ids=sorted({r['instanceid'] for r in rows})
assert len(ids)==400 and len(names)==19 and len(rows)==400*19
d={(r['solverid'],r['instanceid']):int(Decimal(r['score'])*S) for r in rows}
ab=[names[6],names[12]]
w=[[d[s,id0] for id0 in ids] for s in ab]
r,=[r for r in csv.DictReader((root/'audit/fragmentation.csv').open()) if
    (r['year'],r['i'],r['j'],r['p'],r['h'])==('2026','6','12','2500','24')]
omit=set(map(int,r['hidden_ids'].split()))
assert len(omit)==len(r['hidden_ids'].split())==24 and int(r['segments'])==5 and int(r['k'])==291
assert all(0 <= i < 2*len(ids) and c < w[i%2][i//2] <= H for i in omit)
def tag(t):return t if t<=c else ('late' if t<=H else 'fail')
public={k:[tag(a),tag(b)] for k,a,b in zip(ids,*w)}
shown=[[k,s,w[s][i]] for i,k in enumerate(ids) for s in range(2)
       if public[k][s]=='late' and 2*i+s not in omit]
doc=dict(solvers=ab,units='microseconds',public=public,list=shown)
leads=verify(doc)
def early(t):return t if t<=P else 2*P
A,B=w
f=sum(map(early,B))-sum(map(early,A))
g=sum(A)-sum(B)
# Independently subtract the losses of the omitted records from the full-log leads.
x = y = 0
for i in omit:
    t = w[i%2][i//2]
    x += early(t) - ell if i%2 else 2*P - early(t)
    y += H - t if i%2 else t - ell
assert leads == [f-x, g-y] and min(leads) == int(r['exact'])
losses=[sorted((t,2*P-early(t),t-ell) for t in A if c<t<=H),
        sorted((t,early(t)-ell,H-t) for t in B if c<t<=H)]
# Independent upper bound for 25 omissions. Minimise x, y and x+y
# separately at each four-quota split. This relaxation can only help.
groups=[[r for r in side if (r[0]<=P)==s] for s in [True,False] for side in losses]
def sums(group,k):
    return list(accumulate(sorted([x,y,x+y][k] for t,x,y in group),initial=0))
pref=[[sums(group,k) for group in groups] for k in range(3)]
def bound(h):
    upper=-10**15
    for i in range(h+1):
        for j in range(h-i+1):
            for a in range(h-i-j+1):
                quotas=i,j,a,h-i-j-a
                if any(count>len(group) for count,group in zip(quotas,groups)):continue
                x,y,v=[sum(tab[n] for tab,n in zip(data,quotas)) for data in pref]
                upper=max(upper,min(f-x,g-y,(f+g-v)//2))
    return upper
print('upper bounds (total us) for h = 24, 25',bound(24),bound(25))
assert bound(25)<=400*S
# Explicitly visit every pair of contiguous blocks for h=24 including empty ones.
def sums_of_blocks(group,h):
    x=[r[1] for r in group];y=[r[2] for r in group]
    return [(sum(x[i:i+h]),sum(y[i:i+h])) for i in (range(len(group)+1-h) if h else [0])]
opt=-10**15
count=0
for i in range(25):
    first=sums_of_blocks(losses[0],i)
    last=sums_of_blocks(losses[1],24-i)
    for x,y in first:
        for u,v in last:
            count+=1
            opt=max(opt,min(f-x-u,g-y-v))
# Figure 1 reports the Split optimum to three decimals per instance.
assert opt == 487980023 < 800*S
(here/'certificate.json').write_text(json.dumps(doc,indent=1)+'\n')
print('PASS all',count,'Split placements (one per solver). Best',opt,'total us. Mixed witness at least 2 s with 291, 290 impossible even at one second.')
