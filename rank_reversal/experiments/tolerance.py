"""Minimal fragmentation for an absolute 0.01 s/instance loss of guaranteed lead.
The certificate must still give > 1 second on both sides. No time is rounded.
"""
import csv
import numpy as np
from three_blocks import Side,verify,solve
from profiles import ROOT,S,H,load
from collections import Counter
key=lambda r:tuple(r[f] for f in ['year','i','j','p'])
def rows(name):
    with (ROOT/('audit/'+name+'.csv')).open() as f:
        for r in csv.DictReader(f):
            if r['year'] in ('2025','2026'):
                yield {k:(int(v) if v.lstrip('-').isdigit() else v) for k,v in r.items()}
def main():
    prof={y:load(y)[2] for y in (2025,2026)}
    data={key(r):r for r in rows('direct_fixed')}
    last={key(r):r for r in rows('record_curve')}
    loc={key(r):r for r in rows('flexible')}
    exact={(key(r),r['h']):r for r in rows('fragmentation')}
    counts=Counter()
    with (ROOT/'audit/tolerance.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('year i j p k Z target blocks achieved A B hidden_ids'.split())
        for k,r in last.items():
            d=data[k]
            t=prof[k[0]][:,[d['A'],d['B']]]
            p=k[3]*S
            assert r['k']==d['exact1']==r['m']-loc[k]['h']
            threshold=max(400*S+1,r['exact']-400*10000)
            x=d['lead_p_us']-threshold;y=d['lead_q_us']-threshold
            ids,count=solve(Side(t[:,0],0,p),Side(t[:,1],1,p),r['h'],np.array([x,y,x+y]))
            assert ((0<=count<=2)==(loc[k]['two']>=threshold))
            assert 0<count<=exact[k,r['h']]['segments']
            a,b,u,v=verify(t,p,ids,r['h'],threshold-1,count)
            w.writerow([*k,r['k'],r['exact'],threshold,count,min(u,v),a,b,' '.join(map(str,ids))])
            counts[count]+=1
    print('PASS absolute tolerance 0.01 s while retaining >1 s',sorted(counts.items()))
if __name__=='__main__':main()
