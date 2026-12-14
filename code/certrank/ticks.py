"""Certification on an integer grid. All inputs are ticks, margins are in SUM units.
The maximum input sum must fit signed int64. DP uses Python integers for costs.
"""
from itertools import combinations
import numpy as np
from numbers import Integral

def validate(lo, hi, a, H, e=0, truth=None):
    if (not isinstance(a,Integral) or not isinstance(H,Integral)
           or not 0<a<H or not isinstance(e, (Integral,float,np.floating))
           or not 0<=e or not np.isfinite(e) or lo.shape!=hi.shape
           or lo.ndim!=2 or lo.shape[1]!=2 or not len(lo)
           or lo.dtype!=np.int64 or hi.dtype!=np.int64
           or int(H)*len(lo)>=2**63 or (lo<0).any() or (lo>hi).any() or (hi>H).any()):
        raise ValueError('Expected valid int64 intervals, integer window and finite nonnegative sum margin')
    if truth is not None and (truth.shape!=lo.shape or truth.dtype!=np.int64
                              or (truth<lo).any() or (truth>hi).any()):
        raise ValueError('Truth must be a compatible int64 array')



def capped_sum(t, h):
    x = np.sort(t)
    j = np.searchsorted(x, h, side="right")
    return np.r_[np.int64(0), np.cumsum(x)][j] + (len(x)-j)*h


def bands(lo, hi, a, H, extra=()):
    f = np.unique(np.clip(np.concatenate([lo.ravel(), hi.ravel(),
                                          np.array([a, H]), np.asarray(extra, dtype=np.int64).ravel()]), a, H))
    lower = capped_sum(lo[:, 1], f) - capped_sum(hi[:, 0], f)
    upper = capped_sum(hi[:, 1], f) - capped_sum(lo[:, 0], f)
    return f, lower, upper


def state(L, U, e):
    if L.min() > e:
        return 'A'
    if U.max() < -e:
        return 'B'
    if L.max() > e and U.min() < -e:
        return 'R'
    return '?'


def certify_ticks(lo, hi, a, H, e=0):
    validate(lo,hi,a,H,e)
    return state(*bands(lo, hi, a, H)[1:], e)


def gains(lo, hi, truth, a, H):
    """Returns the common grid, base sums, gains (witness x item) and item ids."""
    if not ((lo <= truth) & (truth <= hi)).all():
        raise ValueError('truth outside archive')
    f,L,U = bands(lo,hi,a,H,truth)
    ids = np.flatnonzero((hi > lo).ravel())
    l,t,u = [np.minimum(x.ravel()[ids], f[:, None]) for x in (lo,truth,hi)]
    return f, L, U, np.where(ids%2, t-l, u-t), np.where(ids%2, u-t, t-l), ids


def shortest(base, gain, e, ids):
    """First feasible witness among those with smallest cardinality. Stable item order."""
    best = None
    for v,g in zip(base,gain):
        if v > e:
            return ()
        p = np.argsort(-g,kind='stable')
        k = int(np.searchsorted(v+np.cumsum(g[p]),e,side='right'))+1
        if k <= len(p) and (best is None or k < len(best)):
            best = tuple(int(z) for z in ids[p[:k]])
    return best


def bracket(lo,hi,truth,a,H,e=0):
    validate(lo,hi,a,H,e,truth)
    _,L,U,X,Y,ids = gains(lo,hi,truth,a,H)
    p,q = shortest(L,X,e,ids),shortest(-U,Y,e,ids)
    if p is None or q is None:
        return None
    return p,q,tuple(sorted(set(p)|set(q)))


def exact_reversal(lo,hi,truth,a,H,e=0,prices=None):
    """Exact count or price. Sparse DP stores the best cost per pair of clipped gains.
    prices, if supplied, has the same shape as lo. Use small grids for pseudo-
    polynomial bounds. There is no assumption that separate optimal sets coincide.
    """
    validate(lo,hi,a,H,e,truth)
    _,L,U,X,Y,ids = gains(lo,hi,truth,a,H)
    if prices is not None and (prices.shape!=lo.shape or not np.issubdtype(prices.dtype,np.integer)
                               or (prices<0).any()):
        raise ValueError("prices must be a nonnegative integer array of the archive shape")
    costs = [1]*len(ids) if prices is None else [int(p) for p in prices.ravel()[ids]]

    best = float('inf')
    for i in np.flatnonzero(L+X.sum(axis=1)>e):
        for j in np.flatnonzero(U-Y.sum(axis=1)<-e):
            r,s = max(0,int(e)-int(L[i])+1),max(0,int(e)+int(U[j])+1)
            dp = {(0,0):0}
            for x,y,c in zip(X[i],Y[j],costs):
                if not x and not y:
                    continue
                nxt = dp.copy()
                for (b,d),v in dp.items():
                    if v+c >= best:
                        continue
                    k = min(r,b+int(x)),min(s,d+int(y))
                    if v+c < nxt.get(k,float('inf')):
                        nxt[k] = v+c
                dp = nxt
            best = min(best,dp.get((r,s),float('inf')))
    return best


def brute_reversal(lo,hi,truth,a,H,e=0):
    """Independent subset enumeration recomputing both envelopes by direct sums."""
    ids=np.flatnonzero((lo<hi).ravel())
    f=np.unique(np.clip(np.r_[lo.ravel(),hi.ravel(),truth.ravel(),a,H],a,H))[:,None]
    for k in range(len(ids)+1):
        for S in combinations(ids,k):
            l,u=lo.copy(),hi.copy()
            for z in S:
                l.flat[z]=u.flat[z]=truth.flat[z]
            L=(np.minimum(l[:,1],f)-np.minimum(u[:,0],f)).sum(axis=1)
            U=(np.minimum(u[:,1],f)-np.minimum(l[:,0],f)).sum(axis=1)
            if L.max()>e and U.min() < -e:
                return k
    return float('inf')


def reduce_subset(weights,k,target):
    """Exact-k subset sum to a feasible reversal. Scale times by 2m to clear halves."""
    m=len(weights)
    W=sum(weights)
    assert 0<target<W and 1<=k<=m and min(weights)>0
    M=4*(W+1)
    c=2*m
    H=(1+M)*c
    a=H-k*M-1
    t=np.array([[(1+w)*c,c] for w in weights]+[[c,(1+W-target)*c-m]]+[[a,H]]*(2*m),dtype=np.int64)
    l,u=t.copy(),t.copy()
    l[:m,0]=c
    u[:m,0]=H
    return l,u,t,a,H

