"""Reader-side verification. Copy only this file and certificate.json."""
from pathlib import Path
import json
def verify(doc):
    if not __debug__:raise SystemExit("Run with assertions enabled")
    n=400
    a,b=doc['solvers']
    assert len({a,b})==2 and len(doc['public'])==n
    S=10**6
    c,H,ell=60*S,5000*S,60*S+1
    late=set()
    shown=doc['list']
    assert len(shown)==291
    cells={}
    for key,row in doc['public'].items():
        assert len(row)==2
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
    verify(json.loads(Path(__file__).with_name('certificate.json').read_text()))
    print('PASS both strict wins, 291 late records, no access to withheld times.')
