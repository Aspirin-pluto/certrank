"""Run with python3 -B recheck.py SUPPLEMENT_ROOT. No output files are created."""
import sys, csv, json
from pathlib import Path
from itertools import combinations,groupby
from collections import Counter
from fractions import Fraction
root=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(root),str(root/'experiments')]
import check_satsuma as sat
from par2.check_witnesses import read,C,H
from lp.check import permits
S=10**6; D=400*S
if not __debug__: raise SystemExit("Assertions required.")
def table(n): return list(csv.DictReader((root/'results'/f'{n}.csv').open()))
def key(r): return tuple(int(r[k]) for k in ('year','i','j'))
def witness(n,k):
 with (root/'results'/f'{n}.jsonl').open() as f:
  return next(r for r in map(json.loads,f) if key(r)==k)
def rows(n,k):
 return [{c:int(v) for c,v in r.items() if c!='stage'} for r in table(n) if key(r)==k and r.get('c','60')=='60']
pair=(2026,9,10)
w=witness('heldout_witnesses',pair)
hidden=sat.late-set(w['free']['disclosed'])
assert len(hidden)==50 and len(sat.late)==304
assert hidden==sat.late-set(w['tails']['disclosed'])
assert all(j%2==1 and 75.96*S<=sat.times[j]<=324.72*S for j in hidden)
earlier=(72880000,True);later=(3519110000,True)
leads=[((1-2*i)*sat.gap[t]-sum(sat.losses(t,i)[j] for j in hidden)) for t,i in [(earlier,1),(later,0)]]
assert leads==[438930000,454020050]
print('Supplementary Free timeline: 50 of 304 omitted, 254 disclosed. Mean guaranteed leads',*[x/D for x in leads])
data={k:(names,d) for k,names,d in read(root) if k[0]==2022 and (k in [(2022,4,44),(2022,6,26),(2022,12,43)] or set(names)==set(['kissat-els-v1','kissat-els-v3']))}
names,times=next(v for v in data.values() if 'kissat-els-v1' in v[0]);u,v=[times[names.index('kissat-els-v'+n)] for n in '13']
events=sorted({30*S,H}|{t for t in u+v if 30*S<=t<=H})
def gap(z,left=False):
 return sum(t if t<=z-left else 2*z for t in v)-sum(t if t<=z-left else 2*z for t in u)
assert len(events)==499 and all(gap(z)<0 for z in events)
assert [z for z in events if gap(z,1)>0]==[41398300]
y=41398300;i=events.index(y);x=events[i-1]
width=Fraction((y-x)*gap(y,True),gap(y,True)-gap(x))
assert width==Fraction(1078847,6) and gap(41300000)==489047
print('event: 499 sites before expansion to left limits, positive interval (s)',float((y-width)/S),y/S,'length (ms)',float(width/1000),'gap at 41.3 s',gap(41300000)/S)
# Independent evaluation of the 29-row construction from the paper.
M=3000; H0=6*M-25; tau=H0-3; ell=3*M; P=M+75
A=[1]*13+[ell-41]+[ell+P]*8+[ell+P+6]+[tau]*3+[None]*3
B=[ell-2]*27+[None]*2
def total(z,r,s,left):
 return sum(t if t is not None and t<=z-left else 2*z for t in [s if j in r else a for j,a in enumerate(A)])-sum(t if t is not None and t<=z-left else 2*z for t in B)
def both(h):
 return (total(tau,h,ell,1),-total(H0,h,H0,0))
six=Counter(both(set(h)) for h in combinations(range(14,23),6)); five=both(set(range(14,19)))
assert six==Counter({(33,27):28,(27,33):56}) and five==(3108,5927)
print('exchange: 84 six-run sets',dict(six),'five retained omissions',five)
r=rows('tails_costs',pair)
assert len(r)==61 and all(t['high']==s['low'] for t,s in zip(r,r[1:]))
for eta,expected in [(488000000,(256,256,256,257)),(490800000,(256,256,257,257)),(2400000000,(281,288,288,288)),(3100000000,(281,291,291,293))]:
 a,=[s for s in r if s['low']<=eta<s['high']]
 vals=tuple(a[k] for k in ['kc','kI','optimum','tails']); assert vals==expected
 if eta<500000000: assert permits(pair,eta,256) and not permits(pair,eta,255)
 print('margins',eta/D,vals)
band,=[a for a in rows('bands',(2026,0,1)) if a['h']==8]
assert [band[k] for k in ['low','spacing','exact','overlap','high']]==[15737145003,16540685004,16647920002,16647920004,16801290000]
print('bands: spacing, attainable, count (s)',*[band[k]/D for k in ['spacing','exact','high']])
for k in [(2022,4,44),(2022,6,26)]:
 for r in rows('interval_sites',k):
  if k[1]==6 and r['p']!=72466900: continue
  p=r['p']; col=data[k][1][r['first']]; nums=sorted(2*p-t for t in col if C<t<=p-r['left_p'])
  n=r['na'];L=r['L'];U=r['U']
  if k[1]==4:
   assert len(nums)==62 and n==12
   a=list(range(n)); vals=[sum(nums[t] for t in a)]
   for j in range(n-1,-1,-1):
    for _ in range(len(nums)-n):
     a[j]+=1; vals.append(sum(nums[t] for t in a))
   hits=[i for i,t in enumerate(vals) if L<=t<=U]
   assert hits==list(range(574,579)) and vals[hits[0]]==4181258500
   print('intervals (a): hits at exchanges 574-578, first at 574 (s)',vals[574]/S)
  else:
   matches=sorted(sum(h)-L for h in combinations(nums,n) if L<=sum(h)<=U)
   assert U-L==386380 and matches==([] if r['left_p'] else [122381,181681,371081])
   print('intervals (b): left limit' if r['left_p'] else 'intervals (b): event','target (us)',L,U,'matches minus L',matches)
k=(2022,12,43); w=witness('construct',k); col=data[k][1][0]
for tag,runs in [('reuse',[69,122,27]),('tails',[42,148,28])]:
 d=set(w[tag]['disclosed']); assert sum(v%2 for v in d)==231
 seq=[j in d for t,j in sorted((t,2*j) for j,t in enumerate(col) if C<t<=H)]
 assert seq[0] and [len(list(b)) for _,b in groupby(seq)]==runs
 print(tag,'blocks in time order',runs,'other solver 231, total',len(d))
r=table('overlap');assert len(r)==280
for row in r:
 a={k:int(v) for k,v in row.items()}
 assert a['upper']==max(a['e'],a['h']-a['d'])+a['w'] and a['reuse']-a['free']<=a['upper']
assert [key(row) for row in r if (int(row['upper']),int(row['reuse'])-int(row['free']))==(27,26)]==[k]
r=table('case_curve');assert len(r)==533 and len(set(x['event_us'] for x in r))==279
peak=max(r,key=lambda t:int(t['full_sum_us']));best=min(r,key=lambda t:int(t['joint_cost']))
assert tuple(map(int,peak.values()))==(2259230000,1,12384169030,462) and tuple(map(int,best.values()))==(90129000,0,457849630,307)
print('case: 533 sites with 279 time coordinates,',sum(x['joint_cost']=='307' for x in r),'minimisers')
r=[row for row in table('paired') if row['initial_signs']=='0'];assert len(r)==280
for f,known in [('peak',(259,155)),('individual',(245,205)),('reuse',(186,26)),('rounded',(96,1))]:
 vals=[int(z[f])-int(z['free']) for z in r]
 assert min(vals)==0 and (sum(t>0 for t in vals),max(vals))==known
 print('excess',f,'count above zero and maximum',known)
print('PASS Figures 3–10 and the supplementary Free timeline. Numerical checks use a mix of released scores, witness lists, proof parameters and archived tables.')
