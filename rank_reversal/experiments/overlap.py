"""Evaluate the exchange bounds at an archived optimum per comparison."""
import csv
from pathlib import Path
import numpy as np
from window_round import C,H,cases,problem
root=Path(__file__).resolve().parents[1]
with (root/'results/tails.csv').open() as f:
    rows={(int(r['year']),int(r['i']),int(r['j'])):r for r in csv.DictReader(f)}
def study():
    for y,i,j,t in cases():
        if (y,i,j) not in rows: continue
        z={k:int(v) for k,v in rows[y,i,j].items() if k!='ids'}
        ids,h,left,A,B=problem(t)
        s=z['free_earlier']
        L,X,g,ix=[A,B][s]
        rank=np.argsort(-X,axis=1,kind='stable')
        lengths=(np.take_along_axis(X,rank,axis=1).cumsum(1)+L[:,None]<=0).sum(1)+1
        k=int(lengths.argmin())
        prefix=ids[rank[k,:lengths[k]]]
        assert all(X[k,rank[k,:lengths[k]]]>0)
        p=z['free_p_tick']-z['free_p_left']
        q=z['free_q_tick']-z['free_q_left']
        right=min(q,H-z['free_p_tick']+C+1) if q==H else q
        middle={int(u) for u in ids if u%2==s and p<t.flat[u]<=right}
        assert len(middle)==z['middle']
        w=len(middle.intersection(prefix))
        h0=z['m']-z['free']
        b=max(h0-len(middle),z['exceptions'])
        assert z['tails']-z['free']<=b
        assert z['reuse']-z['free']<=b+w
        yield dict(year=y,i=i,j=j,free=z['free'],reuse=z['reuse'],tails=z['tails'],
                   h=h0,d=len(middle),e=z['exceptions'],w=w,b=b,upper=b+w,
                   first_event=int(h[ix[k]]),first_left=int(left[ix[k]]),
                   first_order=s,first_size=int(lengths[k]))
out=list(study())
assert len(out)==280
with (root/'results/overlap.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=out[0])
    writer.writeheader()
    writer.writerows(out)
for method,col in [('reuse','upper'),('tails','b')]:
    print(method,'total upper bound, zero, tight, max',
          sum(z[col] for z in out),sum(z[col]==0 for z in out),
          sum(z[col]==z[method]-z['free'] for z in out),max(z[col] for z in out))
print('By earlier winner, b and w sums',sum(z['b'] for z in out),sum(z['w'] for z in out))
