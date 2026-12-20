"""Check the stopping rule in Section 5 on both sets of Tails plateaux."""
import csv
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

DIR = Path(__file__).resolve().parents[1]/'results'

def rows(name):
    with (DIR/(name+'.csv')).open(newline='') as f:
        for r in csv.DictReader(f):
            if int(r['year']) in (2025,2026) and int(r.get('c',60))==60:
                yield tuple(int(r[k]) for k in ('year','i','j')), {k:int(v) for k,v in r.items()}

def report(label, data, name, expected):
    assert len(data)==expected
    measures=[0]*5
    for key,(F,R,m,levels) in data.items():
        certified=improve=unresolved=excess=exact_save=0
        prev_t = R
        for h in range(1,m+1):
            t,p,z,i=levels.get(h,(F,F,F,F))
            assert F<=t<=z<=i<=R and F<=p<=z and t<=prev_t
            # Tails discloses m-h+1 on [t,prev_t). Compare with omission h.
            certified+=max(0,prev_t-max(t,i))
            improve+=max(0,min(prev_t,p)-t)
            unresolved+=max(0,min(prev_t,i)-max(t,p))
            exact_save+=max(0,min(prev_t,z)-t)
            excess+=z-t
            prev_t=t
        assert prev_t==F and certified+improve+unresolved==R-F
        assert improve<=exact_save<=improve+unresolved and exact_save<=excess
        for j,v in enumerate([certified,improve,unresolved,exact_save,excess]):
            measures[j]+=Fraction(v,(R-F)*len(data))
    with (DIR/name).open(newline='') as f:
        row,=[r for r in csv.DictReader(f) if r['group']=='All' and r['method']=='Path']
    for j,var in enumerate(['optimal_pct','shorter_pct','open_pct']):
        assert abs(100*measures[j]-Fraction(row[var]))<Fraction(1,10**8)
    print(label, len(data), 'mean fractions (optimal, shorter, unresolved, actually shorter), mean excess',
          *(f'{float(v):.8f}' for v in measures))

if __name__=='__main__':
    horizon={}
    for k,r in rows('anchor_caps'):
        horizon.setdefault(k,(r['F'],r['R'],r['m'],{}))[3][r['h']]=tuple(
            r[col] for col in ('tails','path','exact','overlap'))
    report('Horizon',horizon,'anchor_decisions.csv',108)
    free={}
    for k,r in rows('tails_costs'):
        F,_,m,L=free.get(k,(r['low'],r['low'],r['m'],{}))
        free[k]=(F,r['high'],m,L)
        L[m-r['tails']]=r['high']
    exact={(k,r['h']):r['exact'] for k,r in rows('caps')}
    levels=defaultdict(dict)
    for k,r in rows('path_caps'):
        h=r['h']
        levels[k][h]=(r['path'],exact[k,h],r['overlap'])
    for k,(F,R,m,L) in list(free.items()):
        t=F
        vals={}
        for h in range(m,-1,-1):
            t=L.get(h,t)
            vals[h]=(t,*levels[k].get(h,(F,F,F)))
        free[k]=(F,R,m,vals)
    report('Free',free,'tails_decisions.csv',102)
