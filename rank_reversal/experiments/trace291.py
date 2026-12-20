"""Produce positions of the 24 hidden records for the fixed 2026 example."""
import csv, json, numpy as np
from profiles import ROOT,H,S,load
from swap_budget import costs
from itertools import groupby
p=2500*S
_,names,w=load(2026)
t=w[:,[6,12]]
ids,lead,loss=costs(t,p)
orders=[]
for s in (0,1):
    ix=np.flatnonzero(ids%2==s)
    orders.append(ix[np.argsort(t.ravel()[ids[ix]],kind='stable')])
a,b=orders
r,=[z for z in csv.DictReader((ROOT/'audit'/'swap_budget.csv').open()) if (z['year'],z['i'],z['j'],z['preset_s'])==('2026','6','12','2500')]
def show(name,ix,value):
    assert len(set(ix))==len(ix)==24
    ix=np.array(sorted(ix),dtype=np.int64)
    worst=[int(q) for q in lead-loss[:,ix].sum(axis=1)]
    assert min(worst)==value
    ranks=[[i for i,z in enumerate(v,1) if z in ix] for v in orders]
    return dict(label=name,us=worst,ranks=ranks,ids=list(map(int,ids[ix])))
k,=[{a:int(b) for a,b in d.items()} for d in csv.DictReader((ROOT/'audit'/'record_curve.csv').open()) if [d[b] for b in ('year','i','j','p','h')]==['2026','6','12','2500','24']]
records=[show('Split',list(a[125:148])+[b[121]],k['blocks'])]
def byid(hidden):
    return [z for z,t in enumerate(ids) if t in hidden]
def example(name):
    row,=[d for d in csv.DictReader((ROOT/('audit/'+name+'.csv')).open()) if [d[b] for b in ('year','i','j','p','h')]==['2026','6','12','2500','24']]
    return row
z=example('flexible')
for name,col in [('Two','two'),('Swap','local')]:
    records.append(show(name,byid(list(map(int,z[col+'_ids'].split()))),int(z[col])))
L=a[t.ravel()[ids[a]]<=p][::-1]
R=a[t.ravel()[ids[a]]>p]
assert (k['earlyA'],k['earlyB'],k['lateA'],k['lateB'])==(5,0,19,0)
assert min(lead-loss[:,list(L[41:46])+list(R[:19])].sum(axis=1))==k['window']
def walk(n,k):
    q=list(range(k));yield q.copy()
    for j in range(k-1,-1,-1):
        for c in range(j+1,j+1+n-k):
            q[j]=c
            yield q.copy()
path=[]
for z in walk(len(L),5):
    ix=list(L[z])+list(R[:19])
    if min(lead-loss[:,ix].sum(axis=1))==k['path']:
        path=ix;break
records.append(show('Path',path,k['path']))
g=example('fragmentation')
records.append(show('Exact',byid(list(map(int,g['hidden_ids'].split()))),k['exact']))
obj=dict(earlier=names[6],later=names[12],counts=[len(a),len(b)],by_p=[len(L),int(sum(t.ravel()[ids[b]]<=p))],records=records)
print(json.dumps(obj,indent=2))
