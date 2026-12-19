"""Check the two PAR-2 wins from a partial table, without accessing a full log.

Optimisation, authenticity and the printed claim about the lower bound
are outside this check. Inputs use the 60 s checkpoint on the 1 us clock.
Run with Python 3.10 or later. No packages, scores or solver are required.
"""
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

def check(public,cert):
    S=10**6
    H=5000*S
    C=60*S
    assert cert['window_s']==[30,5000] and cert['metric']=='PAR-2'
    assert cert['year']==2026 and cert['checkpoint_s']==60
    assert cert['late_interval_s']==['60.000001','5000']
    assert len(public)==2 and len(cert['disclosures'])==2
    assert set(public)=={x['solver'] for x in cert['disclosures']}
    first,second=public
    assert set(public[first])==set(public[second])
    n=len(public[first])
    assert 0<n==cert['instances']
    margin=Q(cert['mean_margin_s'])
    assert margin>=0
    ranges={}
    total=listed=0
    for group in cert['disclosures']:
        name=group['solver']
        pub=public[name]
        extra={}
        for row in group['records']:
            k=row['key']
            assert k in pub and pub[k]=='late' and k not in extra
            t=Q(row['time_s'])*S
            assert t.denominator==1 and C<t<=H
            extra[k]=int(t)
        listed+=len(extra)
        data=[]
        for k,x in pub.items():
            if x=='late':
                total+=1
                data.append((extra[k],extra[k]) if k in extra else (C+1,H))
            elif x=='timeout':
                data.append((H+1,H+1))
            else:
                assert type(x)==int and 0<=x<=C
                data.append((x,x))
        ranges[name]=data
    assert total==cert['late_successes']
    # Check the metadata for consistency only. The public table cannot
    # prove the reported path or quota bounds without the full input.
    path,quota=cert['path_size'],cert['quota_lower_bound']
    assert cert['proves_optimality'] is (path==quota)
    method=cert.get('list_method','path')
    if method=='off_path':
        assert margin==Q('1.352')
        assert (path,quota,cert['list_size'])==(258,257,257)
        assert listed==cert['list_size'] and cert['list_matches_quota'] is (listed==quota)
    else:
        assert method=='path' and listed==path==cert.get('list_size',path)
    assert len(cert['wins'])==2 and {r['winner'] for r in cert['wins']}==set(public)
    for win in cert['wins']:
        name=win['winner']
        other=second if name==first else first
        z=Q(win['budget_s'])*S
        assert 30*S<=z<=H
        def price(t):return t if t<=z else 2*z
        worst=sum(price(hi) for lo,hi in ranges[name])
        best=sum(price(lo) for lo,hi in ranges[other])
        lead=Q(best-worst,n*S)
        assert lead>margin and lead==Q(win['guaranteed_mean_lead_s'])
    return listed

if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions.')
    base=Path(__file__).resolve().parent
    public=json.loads((base/'checkpoint.json').read_text())
    for file in list(map(Path,sys.argv[1:])) or sorted(base.glob('Satsuma_*.json')):
        cert=json.loads(file.read_text())
        size=check(public,cert)
        method='off-path' if cert.get('list_method')=='off_path' else 'path'
        print('PASS',file.name,method,'list, both guaranteed leads exceed',
              cert['mean_margin_s'],'s with',size,'disclosures.')
