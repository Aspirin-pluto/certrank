"""Exact grouped computation for the reused Sweep family r=6t.

All uncertain records are in the expensive group at the earlier win.
Enumerate legal sites and the first-solver early quota on the surviving
integer counts. All intervals are in integer ticks, including left limits.
"""
from itertools import product

def test(t):
    r=6*t
    n=18*r; m=21*r; H=15; low=4
    def signed(h,before):
        def cost(a):return a if a<=h-before else 2*h
        return 9*r*cost(10)+9*r*2*h-9*r*cost(11)-3*r*cost(14)-6*r*2*h
    sites=[(h,z,signed(h,z)) for h in [3,4,10,11,14,15]
           for z in [1,0] if h>3 or not z]
    fst=[(h,z,-g-n-1) for h,z,g in sites if -g>n]
    snd=[(h,z,g-n-1) for h,z,g in sites if g>n]
    assert all(10<=p-l<11 for p,l,u in fst)
    assert all(14<=q-l<=15 for q,l,v in snd)
    old=refined=0
    for (p,pl,u),(q,ql,v) in product(fst,snd):
        cap=2*p-low
        # B solves at 10. All late A are unfinished at p and solved by q.
        x=2*p-10
        # First-loss ordering takes all B before any A.
        budget=min(9*r,u//x)
        budget+=min(12*r,(u-budget*x)//cap)
        h=min(budget,(u+v)//cap)
        old=max(old,h)
        for b in range(9*r+1):
            if b*x>u or b*(10-low)>v:break
            high=H if q==H and not ql else 2*q
            a=min(3*r,(u-b*x)//cap,(v-b*(10-low))//(high-14))
            a+=min(9*r,(u-b*x-a*cap)//cap,(v-b*(10-low)-a*(high-14))//(high-11))
            refined=max(refined,a+b)
    assert m-old==89*t+1 and m-refined==90*t+1
    return m-old,m-refined

if __name__=='__main__':
    for t in [1,2,3,4,5,10,20,50,100,1000]:
        print('t, two-class bound, interval bound',t,*test(t))
