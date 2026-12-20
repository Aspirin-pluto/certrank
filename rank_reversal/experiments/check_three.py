"""Check the maximum three-block regret twice. Validate all concrete lists and the upper
exclusion for each reported maximiser using a separate ordered-window decision algorithm."""
from tolerance import key,rows
from profiles import load,S
from three_blocks import Side,solve,raw
import numpy as np
data={y:load(y)[2] for y in (2025,2026)}
D={key(r):r for r in rows('direct_fixed')}
checks=list(rows('three_loss'))
def check_list(r):
    k=key(r);d=D[k]
    t=data[k[0]][:,[d['A'],d['B']]];p=k[-1]*S
    ids=list(map(int,str(r['hidden_ids']).split()))
    assert len(set(ids))==len(ids)==r['h'] and min(raw(t,p,ids))==r['three']
    blocks=0
    mask=set(ids)
    for s in [0,1]:
        order=sorted((int(v),i*2+s) for i,v in enumerate(t[:,s]) if 60*S<v<=5000*S)
        prev=False
        for _,i in order:
            if i in mask:
                blocks+=not prev
                mask.remove(i)
            prev=i in ids
    assert not mask and blocks<=3 and r['exact']-r['three']==r['loss']>=0
    return d,t,p
for r in checks:check_list(r)
assert len(checks)==1768
for minimal in (True,False):
    g=[r for r in checks if r['is_minimum'] or not minimal]
    worst=max(g,key=lambda r:r['loss'])
    d,t,p=check_list(worst)
    x=d['lead_p_us']-worst['three']-1;y=d['lead_q_us']-worst['three']-1
    assert solve(Side(t[:,0],0,p),Side(t[:,1],1,p),worst['h'],np.array([x,y,x+y]))==(None,-1)
    print('PASS',len(g),key(worst),worst['k'],worst['loss'],worst['loss']/400e6,flush=True)
