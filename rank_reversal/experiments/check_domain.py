from itertools import product,combinations_with_replacement
from domain import Domain
def direct(cols,a,h):
    def cost(col,k,l):
        return sum(t if t<=k-l else 2*k for t in col)
    return [max(cost(cols[1-j],k,l)-cost(cols[j],k,l) for k in range(a,h+1) for l in range(1+int(k>a))) for j in (0,1)]
n=0
for h in range(2,7):
    cols=list(combinations_with_replacement(range(1,h+2),2))
    for x,y in product(cols,repeat=2):
        for a in range(1,h):
            d=Domain([x,y],a,h)
            assert min(direct([x,y],a,h))==d.R
            prev=None
            for c in range(a,h):
                signs=d.signs(c)
                assert prev is None or all(i<=j for i,j in zip(prev,signs))
                prev=signs
                for j in (0,1):
                    end=[[t if t<=c or t>h else h if z==j else c+1 for t in col] for z,col in enumerate([x,y])]
                    assert signs[j]==direct(end,a,h)[j], (x,y,a,c,h,end,signs,j)
                n+=1
print('PASS release-facing leads and monotonicity',n)
