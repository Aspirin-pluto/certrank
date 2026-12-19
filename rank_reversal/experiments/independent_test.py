"""Brute-force oracle for the two stages of independent.py."""
from independent import np, pack, sides, combinations


def cases():
    rng=np.random.default_rng(987135)
    for i in range(4000):
        m=int(rng.integers(1,14));q=int(rng.integers(1,m+1))
        u=int(rng.choice([2,5,25,5000000001]))
        a=rng.integers(0,u,(m,2),dtype=np.int64)
        if i%3==0:a[:,1]=u-a[:,0]
        bounds=[]
        for j in range(2):
            bound=int(a[rng.permutation(m)[:q],j].sum())+int(rng.integers(-1,2))
            bounds.append(max(0,bound))
        expected=any((a[list(s)].sum(0)<=bounds).all() for s in combinations(range(m),q))
        yield dict(expected=int(expected)),pack(m,q,*[np.r_[bounds[j],a[:,j]][None,:] for j in range(2)])
    # Enumerate all budgets, not just knots. Compare cardinality decision and witness margins.
    done=0
    while done<1000:
        n=int(rng.integers(2,6));t=rng.integers(1,16,2*n);c=rng.integers(1,16,2*n)
        ids=np.flatnonzero(t>c);m=len(ids);grid=np.arange(3,16)[:,None]
        def direct(w):
            lo=np.minimum(t,c);hi=np.where(t>c,15,t);lo[list(w)]=hi[list(w)]=t[list(w)]
            return [int((np.minimum(grid,lo[j::2])-np.minimum(grid,hi[1-j::2])).sum(1).max()) for j in (1,0)]
        if not m or min(direct(ids))<=0:continue
        k=int(rng.integers(1,m+1));w=ids[:k].tolist();proof,m,q,x,y=sides(t,c,3,15,w,k)
        assert proof[1::2]==direct(w)
        expected=any(min(direct(s))>0 for s in combinations(ids,k-1))
        yield dict(expected=int(expected)),pack(m,q,x,y)
        done+=1
