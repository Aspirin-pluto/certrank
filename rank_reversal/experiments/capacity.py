"""Exact discrete caps for the two later years via fixed-cardinality sum bitsets."""
from math import gcd
from bisect import bisect_right

def shifts(values,k):
    """Nonnegative offsets from the minimum. Use complements for large quotas."""
    if k==0 or k==len(values):return [],0
    if 2*k>len(values):
        values=[-x for x in values[::-1]]
        k=len(values)-k
    return [x-values[0] for x in values],k

def reachable(groups,step):
    # Maintain all previous groups' legal offsets, then take exactly k in this one.
    bits=1
    for vs,k in groups:
        if k==0:continue
        # At size i bit 0 means sum of the smallest i entries of the present list.
        # Process in ascending order. Adding v raises the relative offset by v-v[i-1].
        layer=[bits]+[0]*k
        for j,x in enumerate(vs):
            for ix in range(min(j+1,k),max(0,k-(len(vs)-1-j))-1,-1):
                if ix:layer[ix]|=layer[ix-1]<<((x-vs[ix-1])//step)
        bits=layer[k]
    return bits

def bracket(bits,mid):
    """Reachable predecessor at or below mid and successor strictly above mid."""
    below=(bits&((1<<(mid+1))-1)).bit_length()-1
    rest=bits>>(mid+1)
    assert below>=0 and rest
    above=mid+1+(rest&-rest).bit_length()-1
    return below,above

def exact(out,sites,cols,c,F,candidates):
    active=[sorted(t for t in col if c<t<=5000*10**6) for col in cols]
    best=[max(F,int(z[2]),int(z[4])) for h,z in enumerate(out)]
    for row in sorted(candidates,key=lambda t:-t[1]):
        h,cap,ip,iq,i,j,f,l,M,N=map(int,row)
        if cap<=best[h]:continue
        p,pl,_,s=sites[ip]
        a,b=active[s],active[1-s]
        va=[2*p-x for x in reversed(a[:bisect_right(a,p-pl)])]
        vb=[x-c-1 for x in b[:bisect_right(b,p-pl)]]
        groups=[shifts(va,i),shifts(vb,j)]
        step=gcd(*(x for vs,k in groups for x in vs))
        assert step>=10000 and M<N and l+M<f-M and f-N<l+N
        mid=(f-l-2*M)//(2*step)
        def score(t):
            w=M+t*step
            return min(f-w,l+w)
        if max(score(mid),score(mid+1))<=best[h]:continue
        bits=reachable(groups,step)
        assert (bits.bit_length()-1)*step==N-M and bits&1
        below,above=bracket(bits,mid)
        best[h]=max(best[h],score(below),score(above))
        assert best[h]<=out[h,3]
    return best
