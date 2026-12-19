"""Certification on an integer grid. All inputs are ticks, margins are in SUM units.
"""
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
    # L and U are integer sums. Compare them with integer thresholds so that
    # unsigned tolerances cannot wrap and large int64 values never become float.
    if isinstance(e, (Integral, np.integer)):
        threshold = int(e)
    else:
        threshold = int(np.floor(float(e)))
    if L.min() > threshold:
        return 'A'
    if U.max() <= -(threshold + 1):
        return 'B'
    if L.max() > threshold and U.min() <= -(threshold + 1):
        return 'R'
    return '?'


def certify_ticks(lo, hi, a, H, e=0):
    validate(lo,hi,a,H,e)
    return state(*bands(lo, hi, a, H)[1:], e)


def gains(lo, hi, truth, a, H):
    """Returns the common grid, base sums, gains (witness x item) and item ids."""
    validate(lo, hi, a, H, 0, truth)
    f,L,U = bands(lo,hi,a,H,truth)
    ids = np.flatnonzero((hi > lo).ravel())
    l,t,u = [np.minimum(x.ravel()[ids], f[:, None]) for x in (lo,truth,hi)]
    return f, L, U, np.where(ids%2, t-l, u-t), np.where(ids%2, u-t, t-l), ids
