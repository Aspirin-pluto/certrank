from precision import *
w=rawall()[2025]
for H,ell in [(500000,6001),(5000000000,60000001)]:
    fac=H//500000
    cols=[[t*fac for t in w[i]] for i in [16,18]]
    for side in [0,1]:
        def score(t,z,l): return t if t<=z-l else 2*z
        vals=sorted(set([30*100*fac,ell,H]+[t for col in cols for t in col if 30*100*fac<=t<=H]))
        best={}
        for z in vals:
            for l in [0,1]:
                if z==vals[0] and l:continue
                d=0
                gains=[]
                for a,col in enumerate(cols):
                    for t in col:
                        v=(H if a==side else ell) if ell<=t<=H else t
                        s=-1 if a==side else 1
                        d+=s*score(v,z,l)
                        gains.append(s*(score(t,z,l)-score(v,z,l)))
                g=sorted(gains,reverse=True)
                for k in [0,203,204,205]:
                    best[k]=max(best.get(k,(-10**18,0,0)),(d+sum(g[:k]),z,l))
        print(H,side,{k:(v/(40000*fac),z/(100*fac),l) for k,(v,z,l) in best.items()})
