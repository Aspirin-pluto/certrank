"""The same certificate on two different complete tables (Supplement C).
All extrema occur at an event or its left limit. Enumerate all subsets.
Also check the Tails case where witnesses straddle the last jump at H.
"""
from fractions import Fraction as F
from collections import Counter
from tails import tails

def score(t,z,left=False):
    return t if (t<z or (t==z and not left)) else 2*z

def margins(values,ids,z,left=False):
    def gap(winner):
        worst=[score(t if j in ids else (9 if (j//4)==winner else 3),z,left)
               for j,t in enumerate(values)]
        return (-1)**winner*(sum(worst[4:])-sum(worst[:4]))
    return gap(0),gap(1)

def audit(last):
    values=[3,8,7,last,7,6,4,4]
    cert={0,1,2,4,5,6,7}
    counts=Counter()
    sites=[(s,left) for s in range(1,10) for left in (False,True) if s!=1 or not left]
    for mask in range(256):
        ids={j for j in range(8) if mask>>j&1}
        peaks=tuple(map(max,zip(*(margins(values,ids,*s) for s in sites))))
        if min(peaks)>4:
            counts[len(ids)]+=1
    print(last,dict(counts),margins(values,cert,F(31,8)),margins(values,cert,7))
    assert min(counts)==(7 if last==4 else 6)
    assert margins(values,cert,F(31,8))[0]==F(19,4)
    assert margins(values,cert,7)[1]==6
    if last==9:
        keep={0,3,4,5,6,7}
        assert min(map(max,zip(*(margins(values,keep,*s) for s in sites))))>4

if __name__=='__main__':
    if not __debug__: raise SystemExit('Enable assertions')
    for last in [4,9]: audit(last)
    col=([(8,0)],[(9,1),(9,3)])
    sites=[(s,left) for s in (1,2,3,8,9) for left in (False,True) if s!=1 or not left]
    curve={(s,l): 2*score(9,s,l)-score(8,s,l)-2*s for s,l in sites}
    assert (curve[9,True],curve[9,False])==(10,-8)
    for i in (0,1):
        hidden,(p,q),_,_=tails(i,{s:g for s,g in curve.items() if s[0]==9},col[i],2,9,2)
        assert p==(9,True) and q==(9,False)
    print('PASS list example and coincident witness event times')
