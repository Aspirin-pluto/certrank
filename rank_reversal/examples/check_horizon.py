"""Verify each two-second certificate using only its list and the public table.

The full competition log and all computed thresholds are deliberately absent
from this check. The two lists are alternatives and must not be pooled.
"""
from pathlib import Path
import json
from decimal import Decimal

BASE = Path(__file__).resolve().parent
S = 10**6
C, H = 60*S, 5000*S

def check(public,cert):
    a,b = cert["early_winner"],cert["final_winner"]
    assert a!=b and set(public)==set(cert["disclosures_us"])=={a,b}
    assert set(public[a])==set(public[b]) and len(public[a])==400
    early,final = cert["early_us"],cert["final_us"]
    assert type(early) is int and 30*S<=early<H and final==H
    assert cert["margin_us"]==2*S
    intervals={}
    for name,rows in public.items():
        known=cert["disclosures_us"][name]
        assert all(rows.get(k)=="late" and type(v) is int and C<v<=H
                   for k,v in known.items())
        bounds=[]
        for k,v in rows.items():
            if k in known:
                bounds.append((known[k],known[k]))
            elif v=="late":
                bounds.append((C+1,H))
            elif v=="timeout":
                bounds.append((H+1,H+1))
            else:
                assert type(v) is int and 0<=v<=C
                bounds.append((v,v))
        intervals[name]=bounds
    count=sum(map(len,cert["disclosures_us"].values()))
    assert count==274 and sum(lo!=hi for d in intervals.values() for lo,hi in d)==42
    leads=[]
    for winner,other,t in [(a,b,early),(b,a,final)]:
        def price(x):
            return x if x<=t else 2*t
        lead=sum(price(lo) for lo,_ in intervals[other])-sum(price(hi) for _,hi in intervals[winner])
        assert lead>len(public[winner])*cert["margin_us"]
        leads.append(lead)
    assert leads==cert["guaranteed_totals_us"]
    return count, [str(Decimal(x)/(400*S)) for x in leads]

if __name__=='__main__':
    if not __debug__: raise SystemExit("Enable assertions.")
    public=json.loads((BASE/"Horizon_6_14_public.json").read_text())
    for method in ("path","exact"):
        cert=json.loads((BASE/("Horizon_6_14_"+method+".json")).read_text())
        count,leads=check(public,cert)
        print("PASS",method,count,"records. Guaranteed leads at 1305.449999 and 5000 seconds:",*leads)
