from precision import *
from itertools import accumulate
import numpy as np
rows=list(csv.DictReader((work/'cents.csv').open()))
known=defaultdict(dict)
for r in rows:
    known[r['mode'],int(r['year']),int(r['i']),int(r['j'])][int(r['h'])]=int(r['exact'])
data=rawall()
def greedy(curve,late,s,T,ell,H):
    # At least one public win. Keep the shortest prefix of descending gains.
    rank=10**6
    for (z,l),g in curve.items():
        advantage=(1-2*s)*g
        if advantage<=T: continue
        if z-l<ell:return 0
        x=[(H if z-l==H else 2*z)-t for t,_ in late[s] if t<=z-l]
        x+=[(t if t<=z-l else 2*z)-ell for t,_ in late[1-s]]
        loss=sum(x)
        if loss<advantage-T:return 0
        for r,v in enumerate(sorted(x,reverse=True),1):
            loss-=v
            if loss<advantage-T:
                rank=min(rank,r)
                break
    assert rank<10**6
    return rank
refs={('Horizon',int(r['year']),int(r['i']),int(r['j'])):int(r['exact']) for r in csv.DictReader((base/'results/anchor_reference.csv').open())}
refs.update({('Free',int(r['year']),int(r['i']),int(r['j'])):int(r['free']) for r in csv.DictReader((base/'results/heldout_exact.csv').open())})
n=Counter();d={}
for y,all_ in sorted(data.items()):
    for i,j in combinations(range(len(all_)),2):
        cols=all_[i],all_[j]
        domains,late=prep(cols,500000,6001)
        for mm,ff,tt,_,pp,qq,curve in domains:
            if tt<=40000:continue
            key=mm,y,i,j
            if ff<=40000:
                n[mm,'joint']+=1
                d[key]=sum(map(len,late))-max(h for h,z in known[key].items() if z>40000)
            else:
                n[mm,'public']+=1
                d[key]=max(greedy(curve,late,s,40000,6001,500000) for s in [0,1])
print(n)
print('matched aggregate',sum(v for (m,y,i,j),v in d.items() if m=='Horizon'),sum(d['Free',y,i,j] for m,y,i,j in d.keys() if m=='Horizon'))
print('common keys',len(set(refs)&set(d)), 'delta',set(refs)^set(d),[(k,v,refs[k]) for k,v in d.items() if v!=refs[k]])
