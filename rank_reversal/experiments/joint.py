"""Mixed-mask panel for reuse and add-one."""
from audit import ROOT, S, H, TIERS, read, load, reveal, certify_ticks, np
from certrank.ticks import gains
from functools import lru_cache
@lru_cache(None)
def panel(y,n,seed=0,mode='mixed'):
    _,names,W=load(y)
    t=np.minimum(W,H)
    assert mode=='mixed' and n==400 and seed==0
    tiers=TIERS
    c=np.random.default_rng(y+10000*seed).choice(tiers,size=t.shape)
    return names,t,c

def inputs(y,n,i,j,seed=0,scale=S,mode='mixed'):
    from numbers import Integral
    if not isinstance(scale, Integral) or not 0 < scale <= S or S % scale:
        raise ValueError('scale must be an integer divisor of S in (0, S]')
    names,t,c=panel(y,n,seed,mode)
    unit=S//scale
    truth=np.ascontiguousarray((t[:,[i,j]]+unit//2)//unit)
    l=np.minimum(truth,c[:,[i,j]]//unit)
    return l,np.where(l<truth,5000*scale,truth),truth
