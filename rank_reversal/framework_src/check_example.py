"""Fig. 2. Constructed example in integer ticks, distinct from competition data."""
import json
from pathlib import Path
from itertools import product
from collections import Counter

if not __debug__:
    raise RuntimeError("Enable assertions.")
spec = json.loads(Path(__file__).with_name("flow.json").read_text())["example"]
A, B = [1]*11, [18]*10+[7]
a = [20,22,24,26,28,30,268,268,268,268]
b = [20]*4+[28]*4+[268]*2
n, c, p, H, eps = 21, 19, 26, 268, 2
assert n == len(A+a) == len(B+b)
ell, threshold = c+1, n*eps+1
def cost(t,z):
    return t if t <= z else 2*z
def gap(x,y,z):
    return sum(cost(t,z) for t in y) - sum(cost(t,z) for t in x)
def worst(u,v):
    def fill(items,bits,t):
        return [t if bit=='1' else x for x,bit in zip(items,bits)]
    return (gap(A+fill(a,u,H),B+fill(b,v,ell),p),
            -gap(A+fill(a,u,ell),B+fill(b,v,H),H))
zero='0'*10
full=worst(zero,zero)
assert full==(164,318)
u,v='0101110000','1000000011'
assert [k.count('1') for k in (u[:4],v[:4],u[4:],v[4:])]==[2,1,2,2]
assert worst(u,v)==(44,44) and min(worst('1'*10,'1'*10))<threshold
# A is in decreasing time order on the path. The other selections stay fixed.
loss=[2*p-t for t in a[3::-1]]
assert loss==spec['firstLoss']
states=['1100','1010','1001','0101','0011']
windows=['1100','0110','0011']
def check(pattern):
    W=sum(w for w,bit in zip(loss,pattern) if bit=='1')
    leads=worst(pattern[::-1]+u[4:],v)
    assert leads==(100-W,W-12)
    assert (min(leads)>=threshold)==(55<=W<=57)
    return W
assert [check(m) for m in states]==[54,56,58,60,62]
assert [check(m) for m in windows]==[54,58,62]
assert states[1][::-1]==u[:4] and check(states[1])==spec['target']
assert spec["interval"]==[12+threshold,100-threshold]
common=''.join(str(int(x)*int(y)) for x,y in zip(*windows[:2]))
assert common=='0100' and common.count("1")==spec["hidden"]-1
short=common[::-1]+u[4:]
assert worst(short,v)==(72,48)
assert (short+v).count("0")==14
# Exhaust every mask by combining the two histograms of actual endpoint losses.
def options(side):
    hist=Counter()
    for mask in product("01",repeat=10):
        r,s=worst(mask,zero) if side==0 else worst(zero,mask)
        hist[mask.count('1'),full[0]-r,full[1]-s]+=1
    return hist
a0,b0=options(0),options(1)
by_h=Counter()
for (i,x,y),m in a0.items():
    for (j,z,w),k in b0.items():
        if min(full[0]-x-z,full[1]-y-w)>=threshold:
            by_h[i+j]+=m*k
assert sum(a0.values())*sum(b0.values())==2**20
assert max(by_h)==7 and (u+v).count('0')==13
print("PASS  Figure 2 schematic. 2^20 masks, K=13. Path hits 56, Window crosses [55,57] and gives 14 records by intersection.")
