"""For every exact-feasible record budget, try improving the best hidden blocks by single exchanges."""
from pathlib import Path
import tempfile, csv
import numpy as np
from profiles import ROOT,H,S,load
from block_score import score,engine
from swap_budget import costs,improve
from itertools import groupby
def data():
    with (ROOT/'audit'/'record_curve.csv').open() as f:
        yield from ({k:int(v) for k,v in r.items()} for r in csv.DictReader(f))
def solve(ff):
    previous=None
    for (y,i,j,p),group in groupby(data(),lambda r:(r['year'],r['i'],r['j'],r['p'])):
        if y!=previous:
            w=load(y)[2];previous=y
        first=i if np.where(w[:,i]<=p*S,w[:,i],2*p*S).sum()<np.where(w[:,j]<=p*S,w[:,j],2*p*S).sum() else j
        t=w[:,[first,i+j-first]]
        ids,leads,loss=costs(t,p*S)
        order=[]
        for s in [0,1]:
            indices=np.flatnonzero(ids%2==s)
            order.append(indices[np.argsort(t.ravel()[ids[indices]],kind='stable')])
        a,b=[t.ravel()[ids[x]].tolist() for x in order]
        for r in group:
            h=r['h']
            best,(_,_,u,n,v,m)=score(ff,a,b,[(p*S,0,int(leads[0]))],h,int(leads[1]))
            hidden=np.zeros(len(ids),bool)
            hidden[order[0][u:u+n]]=True
            hidden[order[1][v:v+m]]=True
            assert hidden.sum()==h and best==r['blocks']==min(leads-loss[:,hidden].sum(axis=1))
            new,final,trace=improve(ids,leads,loss,hidden)
            assert new.sum()==h and best<=min(final)<=r['exact']
            yield [y,i,j,p,h,u,n,v,m,len(trace),min(final)]
def main():
    with tempfile.TemporaryDirectory() as tmp,(ROOT/'audit'/'local_records.csv').open('w',newline='') as target:
        f=engine(tmp)
        w=csv.writer(target,lineterminator='\n')
        w.writerow('year i j p h A_start A_count B_start B_count steps swap'.split())
        for k,z in enumerate(solve(f)):
            w.writerow(z)
        print(k+1,'local optima')
if __name__=='__main__':main()
