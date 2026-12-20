"""Sparse search fallback and exact nonnegative offset DP for dense quotas.
In each list offset zero is its cheapest prefix. The cheapest future
completion after scanning j entries bounds every remaining bitset.
"""
from capacity import shifts
from itertools import accumulate

def tick_search(default):
    def solve(branch,best):
        cap,groups,step,f,g,_=branch
        goal=(f-g)//(2*step)
        if goal>25000000 or max(min(k,len(v)-k) for v,k in groups)<12 or step>100:
            return default(branch,best)
        # Cap at the furthest lattice point that can strictly improve best.
        top=(f-best-1)//step
        if top<0: return best,0,0
        groups=sorted([(tuple(x//step for x in v0),k0)
                     for v,k in groups for v0,k0 in (shifts(v,k),)],key=lambda z:-z[1])
        mask=(1<<(top+1))-1
        bits=1
        for xs,k in groups:
            if not k: continue
            sums=list(accumulate(xs,initial=0))
            layer=[bits]+[0]*k
            for j,x in enumerate(xs):
                if j>=k and x-xs[k-1]>top: break
                for i in range(min(j+1,k),0,-1):
                    if not layer[i-1]:continue
                    offset=x-xs[i-1]
                    if offset>top:continue
                    if i<k and (j+1+k-i>len(xs) or offset+sums[j+1+k-i]-sums[j+1]-sums[k]+sums[i]>top):
                        continue
                    layer[i]|=(layer[i-1]<<offset)&mask
                for r in (goal,goal+1):
                    if min(f-r*step,g+r*step)==cap and (layer[k]>>r)&1:
                        return cap,0,0
            bits=layer[k]
            assert bits&1
        low=(bits&((1<<(goal+1))-1)).bit_length()-1
        other=bits>>(goal+1)
        opt=max(best,min(f-low*step,g+low*step))
        if other:
            high=goal+(other&-other).bit_length()
            opt=max(opt,min(f-high*step,g+high*step))
        assert opt<=cap
        return opt,0,0
    return solve
