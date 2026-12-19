"""Exact checks for the two three-row families.

Use Python 3 with assertions enabled. H+1 represents a failure.
For quota masses one and two this rebuilds all observed event scores,
adverse losses, integer choices and the two-dimensional fractional hull
within each vector of integral quotas. Solver counts are represented by
run types. A singleton is always visited by the exchange path or dominated
by the cheapest singleton in the same group. The second threshold is
clipped at F and is an upper bound on all higher thresholds in these cases.
"""
from itertools import groupby
from fractions import Fraction

def tables(A,B,a,c,H):
    assert len(A)==len(B)
    lo=c+1
    kinds=[(s,t,len(list(it))) for s,solver in enumerate((A,B)) for t,it in groupby(sorted(solver)) if lo<=t<=H]
    sites=[]
    for z in sorted({a,lo,H,*(t for t in A+B if a<=t<=H)}):
        for left in ([1,0] if z>a else [0]):
            def cost(t):
                return t if t<=z-left else 2*z
            g=sum(cost(t) for t in B)-sum(cost(t) for t in A)
            x=[cost(H)-cost(t) if not s else cost(t)-cost(lo) for s,t,_ in kinds]
            y=[cost(H)-cost(t) if s else cost(t)-cost(lo) for s,t,_ in kinds]
            sites.append((z,left,g,x,y))
    F=max(max(g-sum(q*k for q,(_,_,k) in zip(x,kinds)),-g-sum(q*k for q,(_,_,k) in zip(y,kinds))) for _,_,g,x,y in sites)
    R=min(max(g for _,_,g,_,_ in sites),max(-g for _,_,g,_,_ in sites))
    if F>=R:return
    Z=[R,F,F]
    I=[R,F,F]
    for p,lp,g,x,_ in sites:
        if g<=F:continue
        for q,lq,d,_,y in sites:
            if -d<=F:continue
            first=min((p,-lp),(q,-lq))
            rows={}
            # Only hidden masses 1,2 are needed, since all thresholds decrease with mass.
            for j,(s,t,n) in enumerate(kinds):
                for k in range(-1,j+1):
                    if k==j and n==1:continue
                    hidden=[j] if k==-1 else [j,k]
                    h=len(hidden)
                    f=g-sum(x[i] for i in hidden)
                    z=-d-sum(y[i] for i in hidden)
                    Z[h]=max(Z[h],min(f,z))
                    tag=tuple(sorted((kinds[i][0],kinds[i][1]<=sum(first)) for i in hidden))
                    rows.setdefault(tag,[]).append((f,z))
            for tag,leads in rows.items():
                h=len(tag)
                for f,z in leads:
                    I[h]=max(I[h],min(f,z))
                    if f>z:
                        for r,s in leads:
                            if r<s:
                                I[h]=max(I[h],(f*s-r*z)//(f-z+s-r))
    return F,R,Z,I,sites,kinds

def mix(sites,kinds,early,late,first,second,alpha):
    indices={(s,t):i for i,(s,t,_) in enumerate(kinds)}
    i=indices[first]
    j=indices[second]
    row={(z,left):(g,x,y) for z,left,g,x,y in sites}
    g,x,_=row[early]
    minus,_,y=row[late]
    return (g-alpha*x[i]-(1-alpha)*x[j],-minus-alpha*y[i]-(1-alpha)*y[j])


if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    for d in range(1,101):
        c=2*d-1
        H=6*d
        A=[2*d,4*d,H+1]
        B=[4*d,H,H]
        F,R,Z,I,sites,kinds=tables(A,B,c,c,H)
        assert (F,R,Z,I)==(0,2*d,[2*d,0,0],[2*d,d,0])
        # Both A records belong to the same group at the earlier site.
        assert mix(sites,kinds,(4*d,0),(H,0),(0,2*d),(0,4*d),Fraction(1,2))==(d,d)
    print('PASS scaled three-row family, d = 1,...,100')

    for p in range(4,104):
        D=2*p-2
        H=(3*p-7)*D+2
        A=[2,2,H+1]
        B=[2,p,H]
        F,R,Z,I,sites,kinds=tables(A,B,1,1,H)
        assert (F,R,Z,I)==(0,D,[D,0,0],[D,1,0])
        # This fractional mix crosses the two solver groups.
        assert mix(sites,kinds,(p,1),(H,0),(0,2),(1,2),Fraction(1,D))==(D-1,D-1)
    print('PASS LP separation family, p = 4,...,103')
