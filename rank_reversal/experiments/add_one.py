"""Exact integer separation of a two-row fractional cardinality cover.
No floating-point LP tolerances. All selected records are checked on the archive.
"""
import numpy as np
from joint import gains, certify_ticks, reveal
from reuse import prefix


def cover(x,y,r,s,k):
    """Return an integral cover of size <= k+1 or prove fractional infeasibility at k."""
    n=len(x)
    def top(w):
        ids=np.argsort(w,kind='stable')[n-k:] if k else np.array([],dtype=int)
        return int(x[ids].sum()),int(y[ids].sum()),set(ids)
    a=top(x); b=top(y)
    if a[0]<r or b[1]<s: return None
    if a[1]>=s: return a[2]
    if b[0]>=r: return b[2]
    while True:
        # A needs more y, B needs more x. Optimise normal to their chord.
        u,v=b[1]-a[1],a[0]-b[0]
        if u*int(x.max())+v*int(y.max()) < 2**63:
            w=u*x+v*y
        else:
            w=u*x.astype(object)+v*y.astype(object)
        c=top(w)
        score=lambda p:u*p[0]+v*p[1]
        if score(c)<u*r+v*s: return None
        if c[0]>=r and c[1]>=s: return c[2]
        if score(c)==score(a):
            # Both endpoints maximise the same weight. Swap tied items one at
            # a time. At the first x crossing the previous set meets y.
            z=b[2].copy(); total=b[0]
            for i,j in zip(sorted(b[2]-a[2]),sorted(a[2]-b[2])):
                assert w[i]==w[j]
                total+=int(x[j])-int(x[i])
                if total>=r: return z|{j}
                z.remove(i); z.add(j)
            raise AssertionError('missing crossing')
        if c[0]<r: b=c
        else: a=c


def solve_box(l,h,t,start,end,e=0):
    _,L,U,X,Y,ids=gains(l,h,t,start,end)
    L=L-e; U=U+e
    p=prefix(L,X,set()); q=prefix(-U,Y,set())
    z=min(prefix(-U,Y,p),prefix(L,X,q),key=len)
    def side(base,g):
        margin=base+g.sum(1)
        take=margin>np.maximum.accumulate(np.r_[0,margin[:-1]])
        return g[take],margin[take]
    x,m=side(L,X); y,n=side(-U,Y)
    stack=[(0,len(m)-1,0,len(n)-1)]; calls=0
    while stack and len(z)>max(len(p),len(q))+1:
        i,j,a,b=stack.pop(); calls+=1
        # Hidden gains increase with time. Use earliest gains, largest margins.
        r=int(x[i].sum()-m[j])+1; s=int(y[a].sum()-n[b])+1
        candidate=cover(x[i],y[a],r,s,len(z)-2)
        if candidate is None: continue
        if i==j and a==b:
            z=candidate
            stack.append((i,j,a,b))
        elif j-i>=b-a:
            mid=(i+j)//2; stack.extend([(mid+1,j,a,b),(i,mid,a,b)])
        else:
            mid=(a+b)//2; stack.extend([(i,j,mid+1,b),(i,j,a,mid)])
    chosen=ids[sorted(z)].tolist()
    assert certify_ticks(*reveal(l,h,t,chosen),start,end,e)=='R'
    return chosen,calls,len(m)*len(n)
