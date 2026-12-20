"""Reader-side verification. Copy only this file and certificate.json."""
from pathlib import Path
import json


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Repeated field or instance in certificate")
    return result


def verify(doc):
    if not __debug__:raise SystemExit("Run with assertions enabled")
    n=400
    assert doc['units'] == 'microseconds'
    assert isinstance(doc['solvers'], list)
    a,b=doc['solvers']
    assert all(isinstance(name, str) and name.strip() for name in (a,b))
    assert a != b and isinstance(doc['public'], dict) and len(doc['public']) == n
    S=10**6
    c,H,ell=60*S,5000*S,60*S+1
    late=set()
    shown=doc['list']
    assert isinstance(shown, list) and len(shown)==291
    cells={}
    for key,row in doc['public'].items():
        assert key and isinstance(row, list) and len(row)==2
        for side,val in enumerate(row):
            k=(key,side)
            if val=='late':
                late.add(k)
                cells[k]=(ell,H)
            elif val=='fail':
                cells[k]=(2*H,2*H)
            else:
                assert type(val)==int and 0<=val<=c
                cells[k]=(val,val)
    assert len(late)==315
    for key,side,value in shown:
        assert type(side) is int and side in (0, 1)
        assert (key,side) in late and type(value)==int and ell<=value<=H
        late.remove((key,side))
        cells[key,side]=(value,value)
    assert len(late)==24
    leads=[]
    for winner,q in enumerate((2500*S,H)):
        sums=[0,0]
        for (_,side),bounds in cells.items():
            t=bounds[int(side==winner)]
            sums[side]+=t if t<=q else 2*q
        adv=sums[1-winner]-sums[winner]
        assert adv>2*n*S
        leads.append(adv)
        print('winner',doc['solvers'][winner],'at',q//S,'seconds. Guaranteed lead',adv,'total us or',adv/(n*S),'s per instance')
    return leads
if __name__=='__main__':
    text = Path(__file__).with_name('certificate.json').read_text()
    verify(json.loads(text, object_pairs_hook=unique_keys))
    print('PASS both strict wins, 291 late records, no access to withheld times.')
