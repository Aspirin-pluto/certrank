"""Build the threshold decision table and report proportions from unrounded lengths."""
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
import csv

if not __debug__:
    raise SystemExit('Enable Python assertions.')

root=Path(__file__).resolve().parent
by=defaultdict(list)
for row in csv.DictReader((root/'results/tails_costs.csv').open()):
    y,a,b,c,n,m,l,u,k,i,o,t=map(int,row.values())
    if c==60 and y in (2025,2026):
        assert k<=i<=o<=min(i+1,t) and l<u
        by[y,a,b].append((l,u,k,i,o,t))
def values(keys):
    series=[]
    for key in keys:
        rows=by[key]
        assert all(i[1]==j[0] for i,j in zip(rows,rows[1:]))
        length=rows[-1][1]-rows[0][0]
        v=[F() for _ in range(11)]
        for l,u,k,i,o,t in rows:
            rr=(k==o,i==o,k==t,t==i,t==i+1,t>=i+2,t==o,t==o>i,t>o and t==i+1,t-o,i-k)
            for j,q in enumerate(rr): v[j]+=F((u-l)*q,length)
        assert sum(v[3:6])==1 and v[3]+v[7]==v[6] and v[7]+v[8]==v[4]
        series.append(v)
    return [sum(t)/len(keys) for t in zip(*series)]
def line(group,keys):
    v=values(keys)
    print(group,len(keys),*(round(100*float(w),7) for w in v[:9]))
    return ' & '.join([group,str(len(keys))]+[f'{float(100*x):.2f}' for x in v[:7]])+r' \\'
if __name__=='__main__':
    fixed=[key for key,rows in by.items() if rows[0][0]<=400000000<rows[-1][1]]
    assert len(by)==102 and len(fixed)==38
    data=[line('Free (1 s)',fixed),r'\midrule']+[line(str(y),[k for k in by if k[0]==y]) for y in (2025,2026)]+[line('All',list(by))]
    (root/'tables/decision.tex').write_text('\n'.join(data)+'\n')
