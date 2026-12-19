"""Main-track data and record reveals."""
from pathlib import Path
from decimal import Decimal
import csv, sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'code'))
from certrank.ticks import certify_ticks
S=10**6
H=5000*S
FILES={2022:'main-seq.csv',2023:'results_main_detailed.csv',2024:'detailed_main.csv'}
TIERS=np.array([10,60,600,3600])*S
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def load(y):
    path=ROOT/'data'/'raw'/f'sc{y}'/FILES[y]
    with path.open(encoding='utf-8-sig',newline='') as f:
        rd=csv.reader(f)
        head=next(rd)
        body=[r for r in rd if r]
    keys=[r[0] for r in body]
    assert len(set(keys))==len(keys)==400
    labels=[]
    cols=[]
    for j,label in enumerate(head[1:],1):
        if label in ('benchmark','verified-result','claimed-result','vresult','aresult','result'):continue
        x=[Decimal(r[j])*S for r in body]
        assert all(v==int(v) for v in x)
        col=np.array(x,dtype=np.int64)
        cap=H
        assert ((col>0)&((col<=cap)|(col==cap*2))).all()
        labels.append(label)
        cols.append(col)
    assert len(set(labels))==len(labels)=={2022:50,2023:42,2024:14}[y]
    return keys,labels,np.array(cols).T.copy()
def reveal(lo,hi,t,ids):
    l,u=lo.copy(),hi.copy()
    l.ravel()[list(ids)]=t.ravel()[list(ids)]
    u.ravel()[list(ids)]=t.ravel()[list(ids)]
    return l,u
