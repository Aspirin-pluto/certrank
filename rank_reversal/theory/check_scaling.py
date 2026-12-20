"""Independent count enumeration. No original paper solver or marginal formulas."""
from itertools import product
def cost(t,site):
    z,l=site
    return t if t<=z-l else 2*z
def count(s):
    # A has 20s late solves at 4 and 10s timeouts, B has 30s at 5.
    n=30*s
    budgets=[(p,l) for p in (1,2,4,5,6) for l in (1,0) if p!=1 or not l]
    def lead(site,i,b,direction):
        # For direction 1, assume the worst for A and the best for B.
        u,v=(6,2) if direction==1 else (2,6)
        C=lambda t:cost(t,site)
        return direction*((30*s-b)*C(5)+b*C(v)-(20*s-i)*C(4)-i*C(u)-10*s*C(99))
    early=[p for p in budgets if lead(p,0,0,1)>n]
    late=[p for p in budgets if lead(p,0,0,-1)>n]
    assert early and late and max(early,key=lambda x:x[0]-x[1]*.25)[0]<=5
    assert all(lead(z,20*s,30*s,w)<=n for z in budgets for w in (-1,1))
    result={}
    for p,q in product(early,late):
        assert p[0]-p[1]<5<=q[0]-q[1]
        a,y=lead(p,0,0,1),lead(q,0,0,-1)
        records={}
        cap=0
        for i in range(20*s+1):
            for b in range(30*s+1):
                x1,y1=lead(p,i,b,1),lead(q,i,b,-1)
                if min(x1,y1)>n:cap=max(cap,i+b)
                val=(x1+y1-a-y,min(x1,y1))
                records[i+b]=max(records.get(i+b,val),val)
        constrained=max(h for h,(_,margin) in records.items() if margin>n)
        for mode in ['Free']+(['Horizon'] if q==(6,0) else [])+(['left'] if q==(6,1) else []):
            z,w=result.get(mode,(0,0))
            result[mode]=max(z,cap),max(w,constrained)
    assert result['Free']==result['Horizon']==(13*s-1,10*s-1)
    assert result['left']==(10*s-1,10*s-1)
    return result
if __name__=='__main__':
    for s in [*range(1,13),20,40]:
        count(s)
        print('s',s,'full',37*s+1,'restricted',40*s+1,'cost at left limit',40*s+1)
    print('PASS 14 scales, both orders from full scores, all count choices and eligible sites.')
