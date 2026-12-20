"""One consecutive hidden block per solver, free to be empty.
Two ordered clocks, A wins earlier. No table of optima as input.
"""
from itertools import accumulate
from random import Random
from profiles import ROOT,H,S,load
import csv

def two_blocks(a,b,room):
    # x nonincreasing, y nondecreasing on A; reversed on B.
    na,nb=len(a),len(b)
    for pairs,sign in ((a,1),(b,-1)):
        assert all((u[0]-v[0])*sign>=0 and (v[1]-u[1])*sign>=0 for u,v in zip(pairs,pairs[1:]))
    x,y,z,w=[list(accumulate((p[k] for p in obj),initial=0)) for obj in (a,b) for k in (0,1)]
    u,v=room
    def feasible(h):
        for i in range(max(0,h-nb),min(na,h)+1):
            j=h-i
            if x[na]-x[na-i]+z[j]>u or y[i]+w[nb]-w[nb-j]>v:continue
            bstart=-1
            for s in range(na-i+1):
                rest=u-x[s+i]+x[s]
                if y[s+i]-y[s]>v:break
                while bstart<nb-j and z[bstart+1+j]-z[bstart+1]<=rest:
                    bstart+=1
                if bstart>=0 and y[s+i]-y[s]+w[bstart+j]-w[bstart]<=v:
                    return s,i,bstart,j
        return None
    lo,hi=0,na+nb+1
    while lo+1<hi:
        h=(lo+hi)//2
        if feasible(h) is not None:lo=h
        else:hi=h
    s,i,t,j=feasible(lo)
    assert i+j==lo
    for k in range(2):assert sum(r[k] for r in a[s:s+i]+b[t:t+j])<=room[k]
    return na+nb-lo,s,i,t,j

def check():
    rng=Random(119)
    for _ in range(1000):
        def gen():
            z=rng.randrange(8)
            return list(zip(sorted(rng.choices(range(8),k=z)),sorted(rng.choices(range(8),k=z),reverse=True)))
        a,b=gen()[::-1],gen()
        room=rng.randrange(30),rng.randrange(30)
        def opts(z):return [z[i:j] for i in range(len(z)+1) for j in range(i,len(z)+1)]
        best=max(len(f)+len(g) for f in opts(a) for g in opts(b) if all(sum(r[k] for r in f+g)<=room[k] for k in range(2)))
        assert two_blocks(a,b,room)[0]==len(a)+len(b)-best
    print('PASS exhaustive block pairs on 1000 small inputs')

def solve(w,i,j,p,ell):
    n=len(w)
    a,b=sorted([w[:,i].tolist(),w[:,j].tolist()],key=sum,reverse=True)
    u=sum(t if t<=p else 2*p for t in b)-sum(t if t<=p else 2*p for t in a)-n*S-1
    v=sum(a)-sum(b)-n*S-1
    assert u>=0 and v>=0
    av=[(2*p-t if t<=p else 0,t-ell) for t in sorted(a) if ell<=t<=H]
    bv=[((t if t<=p else 2*p)-ell,H-t) for t in sorted(b) if ell<=t<=H]
    return two_blocks(av,bv,(u,v))

def main():
    check()
    profiles={}
    d=ROOT/'audit'
    with (d/'fixed_losses.csv').open() as f:rows=list(csv.DictReader(f))
    answers=[]
    for raw in rows:
        key={k:int(raw[k]) for k in ['year','n','i','j','p','ell']}
        y=key['year']
        if y not in profiles:profiles[y]=load(y)[2]
        opt,s,i,t,j=solve(profiles[y],key['i'],key['j'],key['p']*S,key['ell'])
        assert int(raw['exact'])<=opt<=int(raw['block'])
        answers.append(dict(**key,blocks=opt,A_start=s,A_size=i,B_start=t,B_size=j))
    with (d/'blocks.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(answers[0]),lineterminator='\n')
        w.writeheader();w.writerows(answers)
    for y in (2025,2026,20260,2021,2022,2023,2024):
        for p in (1000,2500):
            d=[(int(r['exact']),int(r['reuse']),z['blocks']) for r,z in zip(rows,answers)
               if (z['year'],z['p'],z['ell'])==(y,p,60*S+1)]
            print(y,p,len(d),'blocks missed',sum(e<b for e,r,b in d),'best missed',sum(e<min(r,b) for e,r,b in d),'best excess',sum(min(r,b)-e for e,r,b in d))
if __name__=='__main__':main()
