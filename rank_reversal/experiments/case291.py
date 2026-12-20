"""Compact exhaustive exclusion of <=4 omission blocks for 2026 entries 6 / 12."""
from pathlib import Path
import sys
from five import ROOT, claims, inputs, raw, splits

root = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
rows = claims(root)
row=next(r for r in rows if r['year']=='2026' and r['i']=='6' and r['j']=='12' and r['p']=='2500')
g,f,p,h,z,r,groups=inputs(row, raw(root))
assert (g,f,h,z)==(22862740000,69587930000,24,1390890001)
choices=list(splits(g,f,p,h,z,groups))
print('Quotas, W interval and solved extremes:',choices)
assert len(choices)==2
a,b,c,d=groups
assert [len(x) for x in groups]==[132,122,22,39]
assert all(v[4]%10000==0 for group in groups for v in group)
# A solved x is 0 mod 10000 and B solved x is -1 mod 10000.
grid=[(quota,w) for quota,L,U,M,N in choices for w in range(L,U+1) if (w+quota[1])%10000==0]
assert grid==[((4,1,19,0),21471849999)]
(_,T),=grid
assert c[19][1]-c[18][1]==370440000>22
# The 19 forced unfinished A omissions are a single block. The lone B
# omission consumes one more. Of the four solved A omissions a prefix in
# reversed order can touch the forced block. The rest have <=2 runs.
A=[v[0] for v in a]
B={v[0] for v in b}
tested=0
for bound in range(5):
    t0=T-sum(A[:bound])
    k=4-bound
    if k==0:
        tested+=1
        assert t0 not in B
        continue
    for pos in range(bound+1,132-k+1):
        tested+=1
        assert t0-sum(A[pos:pos+k]) not in B
        for size in range(1,k):
            t1=t0-sum(A[pos:pos+size])
            for q in range(pos+size+1,132-(k-size)+1):
                tested+=1
                assert t1-sum(A[q:q+k-size]) not in B
assert tested==49281
print('A placements',tested,'A/B combinations',tested*len(b),'hits 0')
# Give a witness using only 1-based solve ranks and the raw profiles.
keep=[v for group,ranks in zip(groups,[(2,3,12,87),(121,),range(133,152),()]) for v in group if v[2] in ranks]
leads=(g-sum(v[0] for v in keep),f-sum(v[1] for v in keep))
assert len(keep)==24 and min(leads)==z
print('Five-block witness, total adverse leads in microseconds',leads)
