"""Read public competition timing profiles. 2025 has no cross-column row keys."""
from pathlib import Path
import csv,re
from decimal import Decimal
from collections import Counter
from itertools import combinations
# The profile parser and all Fixed stages use assertions to validate the data.
if not __debug__:
    raise SystemExit("Enable Python assertions (remove -O and PYTHONOPTIMIZE).")

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/raw'
S=10**6
H=5000*S
def plotted(label):
    src=(RAW/'sc2025'/('main-'+label+'.tex')).read_text()
    names=dict(re.findall(r'\\newcommand\{\\solver([a-z])\}\{([^}]+)\}',src))
    tags=re.findall(r'\\solver([a-z])',next(t for t in src.splitlines() if t.startswith(r'\legend')))
    curves=[x for x in src.splitlines() if x.startswith(r'\addplot[color=')]
    assert len(curves)==len(set(tags))==len(tags)==len(names)==22
    out={}
    for tag,row in zip(tags,curves):
        assert f'color=col{tag},' in row
        pts=[(Decimal(v),int(k)) for v,k in re.findall(r'\(([\d.]+), (\d+)\)',row)]
        assert pts.pop()==(10000,len(pts))
        assert [k for _,k in pts]==list(range(1,len(pts)+1))
        assert all(0<=v<=5000 and v*100==int(v*100) for v,_ in pts)
        ts=[int(v*S) for v,k in pts]
        assert sorted(ts)==ts
        out[names[tag]]=ts
    return out

def load(year):
    if year==20260:
        ids,names,w=load(2026)
        prev=set().union(*(set(load(y)[0]) for y in range(2021,2025)))
        def hashes(f):
            return {u.strip().rsplit('/',1)[-1] for u in (RAW/f).read_text().splitlines() if u.strip()}
        y25=hashes('sc2025/SC2025.uri')
        y26=hashes('sc2026/track_main_2026.uri')
        assert len(y25)==400 and y26==set(ids)
        assert (len(prev),len(prev&y25),len(prev&y26),len(y25&y26))==(1559,29,52,8)
        take=[j for j,k in enumerate(ids) if k not in prev|y25]
        assert len(take)==340
        return [ids[j] for j in take],names,w[take].copy()
    if year<=2024:
        from metric_alignment import load_year
        return load_year(year)
    if year==2025:
        curves,sa,un=map(plotted,['ALL','SAT','UNSAT'])
        assert curves.keys()==sa.keys()==un.keys()
        assert all(sorted(sa[k]+un[k])==ts for k,ts in curves.items())
        assert sum(map(len,curves.values()))==6676
        w=np.array([ts+[2*H]*(400-len(ts)) for ts in curves.values()],dtype=np.int64).T.copy()
        for j,n,score in [(0,327,2264.73),(1,321,2423.38),(3,317,2478.45)]:
            assert sum(w[:,j]<=H)==n and abs(w[:,j].mean()/S-score)<=0.005
        return list(range(1,401)),list(curves),w
    assert year==2026
    with (RAW/'sc2026/scores.csv').open() as f:rows=list(csv.DictReader(f))
    main=[r for r in rows if r['solverid'].endswith('[main]')]
    ids=sorted({r['instanceid'] for r in main})
    names=sorted({r['solverid'] for r in main})
    assert (len(rows),len(main),len(ids),len(names))==(13200,7600,400,19)
    assert {'guo_kissat-ae-eg[main]','guo_kissat-ae-hucb[main]'}<=set(names)
    lookup={}
    for r in main:
        t=Decimal(r['score'])*S
        assert int(t)==t
        if r['status'] in ('sat-verified','unsat-verified'):
            assert 0<=t<=H and t==Decimal(r['runtime'])*S
        else:
            assert t==2*H
        lookup[r['instanceid'],r['solverid']]=int(t)
    assert len(lookup)==len(main)
    w=np.array([[lookup[i,n] for n in names] for i in ids],dtype=np.int64)
    assert np.sum(w<=H)==4445
    return ids,names,w

def cases(years=range(2021,2027)):
    for year in years:
        _,names,w=load(year)
        for i,j in combinations(range(len(names)),2):
            yield (year,i,j),(names[i],names[j]),(w[:,i].tolist(),w[:,j].tolist())

if __name__=='__main__':
    seen=set()
    for year in range(2021,2027):
        ids,names,w=load(year)
        print(year,w.shape,'solved',np.sum(w<=H),'public solves',np.sum(w<=60*S),'zeros',np.sum(w==0))
        if year==2026:print('2026 hashes also in 2021–24:',len(set(ids)&seen))
        if year<=2024:seen.update(ids)
