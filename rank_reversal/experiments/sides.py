"""Decide whether all optimal hidden runs could come from one solver.

Use just the full list of count-maximising triples, statuses and times.
For each solver, compute the best second loss at the required number of
post-p runs and the range of first losses among the through-p runs.
No heuristic lists, Free optimum or selected witnesses are read here.
"""
from pathlib import Path
from collections import Counter,defaultdict
import csv,sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'par2'))
from check_witnesses import C,H,read

def project(cols,r,second):
    p,q,u,v,e,h,d=(r[z] for z in ('p','q','u','v','e','h','d'))
    ell=C+1
    penalty=H if q-r['left_q']==H else 2*q
    a,b=[],[]
    for t in cols[r['first']^second]:
        if not C<t<=H:continue
        score=t if t<=q-r['left_q'] else 2*q
        if t<=p-r['left_p']:a.append(t-ell if second else 2*p-t)
        else:b.append(penalty-score if second else score-ell)
    i=h-e if second else e
    if i>len(a) or h-i>len(b):return 'capacity'
    a.sort();b.sort()
    lower=i*((penalty if second else 2*p)-ell)+sum(b[:h-i])-v
    upper=u-(e*(2*p-ell) if second else 0)
    M=sum(a[:i]);N=sum(a[len(a)-i:])
    gap=max((y-x for x,y in zip(a,a[1:])),default=0) if 0<i<len(a) else 0
    if max(lower,M)>min(upper,N):return 'disjoint'
    if not second and h-e<=d:
        assert M<=upper and lower<=upper
        if e==0:return 'middle'
    if M>=lower or N<=upper:return 'extreme'
    if upper-lower+1>=gap:return 'spacing'
    return 'open'

def run():
    ordered=('middle','extreme','spacing','open','disjoint','capacity')
    rows=defaultdict(list)
    with (ROOT/'results/interval_sites.csv').open() as f:
        for r in csv.DictReader(f):
            row={s:int(r[s]) for s in ('year','i','j','first','p','q','left_p','left_q','u','v','e','h','d')}
            rows[tuple(row[s] for s in ('year','i','j'))].append(row)
    assert len(rows)==280 and sum(map(len,rows.values()))==3059
    groups=Counter()
    out=[]
    for k,names,cols in read(ROOT):
        if k not in rows:continue
        flags=[]
        for second in (0,1):
            tests=[project(cols,r,second) for r in rows[k]]
            flags.append(min(tests,key=ordered.index))
        groups[tuple(flags)]+=1
        out.append((*k,len(rows[k]),*flags))
    print('Only earlier winner / only later winner',groups)
    assert len(out)==280 and all(b in ordered[-2:] for *_,a,b in out)
    assert Counter(a if a not in ordered[-2:] else 'impossible' for *_,a,b in out)==dict(middle=218,extreme=49,spacing=5,impossible=8)
    with (ROOT/'results/sides.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['year','i','j','triples','earlier_only','later_only'])
        writer.writerows(out)
    print('PASS single-solver interval projections, 272 feasible and 8 requiring both')
if __name__=='__main__':run()
