"""Direct PAR-2 endpoint checks for the three-block equalities in Theorem 8."""
if not __debug__:
    raise RuntimeError("Enable assertions.")
def test(s):
    n,ell,p,q=33*s-1,3,27,44
    A=[15]*s+[27]*(5*s)+[28]*s
    B=[27]*s+[28]*(7*s)+[36]*s
    def leads(ha,hb):
        def score(ts,mask,t,z):
            xs=[t if bit else v for v,bit in zip(ts,mask)]
            return sum(x if x<=z else 2*z for x in xs)+(n-len(ts))*2*z
        return (score(B,hb,ell,p)-score(A,ha,q,p),
                score(A,ha,ell,q)-score(B,hb,q,q))
    assert leads([0]*len(A),[0]*len(B))==(147*s,95*s)
    a=[1]*s+[0]*(5*s)+[1]*s
    b=[1]*s+[0]*(7*s)+[1]*s
    assert leads(a,b)==(33*s,33*s)
    def three(i,j,h,lead):
        a=[1]*(s+i)+[0]*(5*s-i)+[1]*s
        b=[0]*(8*s-j)+[1]*(s+j)
        assert sum(a+b)==h
        assert sum(sum(u<v for u,v in zip([0]+t,t)) for t in (a,b))==3
        assert leads(a,b)==(lead,lead)
    three(161*s//264,39*s//264,124*s//33,33*s)
    three(7*s//8,s//8,4*s,27*s)
for s in (264,528,792):
    test(s)
print("PASS  Theorem 8. Direct cost checks for the four-block optimum and both three-block equalities at s=264,528,792.")
