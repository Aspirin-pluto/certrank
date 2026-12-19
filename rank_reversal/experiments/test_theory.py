"""Small exact-integer regression checks for the proof constructions.

No SAT times are measured. Run with Python 3.10+ and assertions enabled.
"""
from itertools import combinations, product

def costs(value, h, lam, left):
    return value if value < h or (not left and value == h) else lam*h

def reduction(values, target, lam, known):
    w=[v+1 for v in values]+[1]*len(values)
    W=sum(w)
    m=len(w)
    k=m//2
    T=target+k
    unit=lam*m
    H=4*(W+1)+1
    M=(H if known else lam*H)-1
    a=H*unit-(k*M+1)
    H*=unit
    failure=2*H
    u=H if known else failure
    fixed=[((1+(lam-1)*m)*unit,(1+W-T)*unit-unit//2)]+[(a,failure)]*m+[(a,unit)]*((lam-1)*m)
    assert max([unit*(1+max(w)),*fixed[0]])<a
    expected=any(sum(z)==target for j in range(k+1) for z in combinations(values,j))
    found=False
    for hidden in product((0,1),repeat=m):
        r=sum(hidden)
        s=sum(x*z for x,z in zip(w,hidden))
        def bound(h,left=False,upper=False):
            fee=lambda value:costs(value,h,lam,left)
            base=sum(fee(y)-fee(x) for x,y in fixed)
            worst=unit if upper else u
            return base+sum(unit-fee(worst if z else unit*(1+x)) for x,z in zip(w,hidden))
        ua=bound(a,upper=True)
        lh=bound(H)
        assert ua==(s-T)*unit-unit//2
        assert lh==((k-r)*M+s-T)*unit+unit//2
        assert bound(a)<=bound(H,True)<=lh
        assert ua<=bound(H,True,True)<=bound(H,False,True)
        if r>=k:
            assert (ua<0<lh)==(r==k and s==T)
            found|=ua<0<lh
        if r==0:assert ua<0<lh
    assert found==expected

def peak(m):
    n=2*m+3
    c=6*m+10
    H=c+n-1+m*(c-1)//2
    l,t,v=c+1,c+3,c+6*m
    points=[(c,False)]+list(product([l,t,v,H],(True,False)))
    def gap(h,left,first,other):
        fee=lambda time:costs(time,h,2,left)
        return n*fee(c)-(m+2)*fee(4)-fee(2*H)-fee(first)-(m-1)*fee(other)
    assert max(gap(h,side,H,H) for h,side in points)<n
    assert min(gap(h,side,l,l) for h,side in points)>-n
    assert gap(t,False,t,H)==n+6 and gap(H,False,t,l)==-n-1
    assert gap(v,False,t,v)==n+4*m-4
    assert all(gap(h,side,t,v)<gap(v,False,t,v) for h,side in points if (h,side)!=(v,False))
    assert gap(v,False,H,v)<n
    assert gap(v,False,t,v)-v<n

def binary():
    count=0
    for c10,c01,c11 in product(range(5),repeat=3):
        for r in range(c10+c11+1):
            for s in range(c01+c11+1):
                exact=min(i+j+k for i,j,k in product(range(c10+1),range(c01+1),range(c11+1)) if i+k>=r and j+k>=s)
                assert exact==max(r,s,r+s-c11)
                count+=1
    return count

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use an interpreter with assertions enabled.')
    count=0
    for k in range(1,4):
        for weights in product(range(1,4),repeat=k):
            for b in range(1,sum(weights)):
                for lam,known in [(1,True),(2,True),(2,False)]:
                    reduction(weights,b,lam,known)
                    count+=1
    for m in range(4,10000,2):peak(m)
    print('Hardness constructions',count,'peak examples',len(range(4,10000,2)),'binary covers',binary())
