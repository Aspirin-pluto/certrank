"""Exact small-instance checks of the all-margin frontier, independent of CSV data.

Only the C entry point is shared. Ordinary integer ticks use a small clock,
enumerating event and left-limit budgets, then all counts, hidden subsets
and strict total thresholds. There is no count-, budget- or split-pruning.
"""
import ctypes as ct
import os
import subprocess
import tempfile
import struct
from collections import Counter, defaultdict
from itertools import combinations_with_replacement, product
from pathlib import Path

def library(folder,src):
    target=Path(folder)/'frontier.so'
    subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O2','-shared',
                    '-fPIC',str(src),'-o',str(target)],check=True)
    fun=ct.CDLL(str(target)).frontier
    i,t,p=ct.c_int,ct.c_int64,ct.POINTER(ct.c_int64)
    fun.argtypes=[i,p,i,p,t,t,t,p,p,ct.c_char_p]
    fun.restype=None
    fun.extra=Path(folder)/"caps.dat"
    return fun

def call(fun,late,sites,ell,H,F):
    def pack(rows):
        return (ct.c_int64*sum(map(len,rows)))(*(v for row in rows for v in row))
    out=(ct.c_int64*(11*(len(late)+1)))()
    ops=(ct.c_int64*2)()
    fun(len(late),pack(late),len(sites),pack(sites),ell,H,F,out,ops,os.fsencode(fun.extra))
    return [out[k:k+11] for k in range(0,len(out),11)]

def cost(t,p):
    h,left=p[:2]
    return t if t<h or (t==h and not left) else 2*h

def envelopes(cols,c,H):
    # With a=1 all finite times are in the scoring window.
    ell=c+1
    x,y=cols
    knots={1,H,ell}|{t for t in x+y if t<=H}
    ticks=[(t,l) for t in sorted(knots) for l in (1,0) if t>1 or not l]
    peaks=[-10**9,-10**9]
    F=0
    sites=[]
    for p in ticks:
        totals=[sum(cost(t,p) for t in col) for col in cols]
        diff=totals[1]-totals[0]
        sites.append((*p,abs(diff),int(diff<0)))
        for s in (0,1):
            peaks[s]=max(peaks[s],totals[1-s]-totals[s])
            unfavorable=sum(cost(ell if c<t<=H else t,p) for t in cols[1-s])
            unfavorable-=sum(cost(H if c<t<=H else t,p) for t in cols[s])
            F=max(F,unfavorable)
    return F,min(peaks),[p for p in sites if p[2]>F]

def split_ranges(late,p,q,ell,H):
    # Enumerate all subsets directly, using raw costs; no sorted prefix identities.
    groups=[[] for _ in range(4)]
    for t,s in late:
        early=t<=p[0]-p[1]
        group=int(s!=p[3])+2*int(not early)
        x=abs(cost(H if s==p[3] else ell,p)-cost(t,p))
        y=abs(cost(H if s==q[3] else ell,q)-cost(t,q))
        groups[group].append((x,y))
    gr=[]
    for g in groups:
        pairs=defaultdict(list)
        for mask in range(1<<len(g)):
            xx=yy=0
            for j,(x,y) in enumerate(g):
                if mask>>j&1:xx+=x;yy+=y
            pairs[mask.bit_count()].append((xx,yy))
        gr.append(pairs)
    na,nb=len(groups[0]),len(groups[1])
    gaps=[]
    for g in groups[:2]:
        z=sorted(x for x,y in g)
        gaps.append(max((b-a for a,b in zip(z,z[1:])),default=0))
    mins=defaultdict(lambda:[10**9,10**9])
    chunks=[]
    for i,j,a,b in product(*gr):
        e,h=i+b,i+j+a+b
        # Endpoints for W from the actual early choices. For every
        # choice use the post-p subset with least total second loss.
        points={}
        for first,second,later,last in product(gr[0][i],gr[1][j],gr[2][a],gr[3][b]):
            x=first[0]+second[0]+later[0]+last[0]
            y=first[1]+second[1]+later[1]+last[1]
            z=mins[h,e]
            z[0]=min(z[0],x)
            z[1]=min(z[1],second[1]+later[1])
            W=first[0]+second[0]
            best=points.get(W)
            if best:assert best[0]==x
            if not best or y<best[1]:points[W]=(x,y)
        lo,hi=min(points),max(points)
        step=max(gaps[0] if 0<i<na else 0,gaps[1] if 0<j<nb else 0)
        eff=min(i,na-i)+min(j,nb-j)
        chunks.append((h,e,i,j,lo,hi,points,step,eff))
    return mins,chunks

def compare(fun,cols,c,H,stats):
    F,R,sites=envelopes(cols,c,H)
    stats['tested']+=1
    if R<=F:return
    stats['nonempty']+=1
    late=[(t,s) for s,col in enumerate(cols) for t in col if c<t<=H]
    m=len(late)
    rows=call(fun,late,sites,c+1,H,F)
    for p in sites:assert p[0]-p[1]>=c+1
    ceilings=[F]*(m+1)
    details=[ [F]*4 for _ in range(m+1) ]
    witnesses=set()
    candidates={}
    for ip,p in enumerate(sites):
        for iq,q in enumerate(sites):
            if ip>=iq or p[3]==q[3]:continue
            if q[0]==H: stats['H-' if q[1] else 'H']+=1
            mins,chunks=split_ranges(late,p,q,c+1,H)
            for theta in range(F+1,R+1):
                u,v=p[2]-theta,q[2]-theta
                for (h,e),(x,y) in mins.items():
                    if x<=u and y+max(0,e*(2*p[0]-c-1)-u)<=v:
                        ceilings[h]=max(ceilings[h],theta)
                for h,e,i,j,lo,hi,points,step,eff in chunks:
                    x0,y0=points[lo]
                    # An increase in W raises the first loss and reduces
                    # the second by the same amount. Evaluate every theta.
                    assert all(x-x0==w-lo==y0-y for w,(x,y) in points.items())
                    left=lo+y0-v
                    right=lo+u-x0
                    over=max(left,lo)<=min(right,hi)
                    extreme=any(points[w][0]<=u and points[w][1]<=v for w in (lo,hi))
                    feasible=any(x<=u and y<=v for x,y in points.values())
                    spacing=extreme or (over and right-left+1>=step)
                    single=extreme or (eff<=1 and feasible)
                    assert not (spacing or single) or feasible
                    assert not feasible or over
                    for z,yes in enumerate([extreme,spacing,over,single]):
                        if yes:details[h][z]=max(details[h][z],theta)
                    if over:
                        candidates[h,ip,iq,i,j,p[2]-x0+lo,q[2]-y0-lo,lo,hi]=theta
                    if spacing and theta==rows[h][2]:witnesses.add((h,ip,iq,e,i,j))
    wanted=Counter()
    for (h,*rest),cap in candidates.items():
        low=ceilings[h+1] if h<m else F
        if cap>max(F,details[h][1],details[h][3]):
            wanted[(h,cap,*rest)]+=1
    found=Counter(struct.iter_unpack('=10q',fun.extra.read_bytes()))
    assert wanted==found,(cols,c,H,wanted,found)
    stats['residuals']+=sum(wanted.values())
    for h,row in enumerate(rows):
        err=(cols,c,H,F,R,h,row,ceilings,details[h])
        assert row[0]==ceilings[h], err
        low=ceilings[h+1] if h<m else F
        assert [max(F,z) for z in row[1:5]]==details[h],err
        if row[0]==low:continue
        stats['bands']+=1
        stats['ticks']+=row[0]-low
        test=[max(low,z) for z in row[1:5]]
        assert test==[max(low,z) for z in details[h]],err
        if row[2]>low:
            assert row[5]==row[2] and (h,*row[6:]) in witnesses,err
        stats['spacing_adds']+=int(test[1]>test[0])
        stats['single_adds']+=int(test[3]>test[0])
        stats['spacing_above_single']+=int(test[1]>test[3])
        stats['single_above_spacing']+=int(test[3]>test[1])
        stats['overlap_shortfall']+=int(test[2]<row[0])

def main(src):
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    stats=Counter()
    with tempfile.TemporaryDirectory() as d:
        fun=library(d,src)
        for n,times,cs in [(2,range(1,8),(1,3,5)),(3,(1,2,3,5,6,7),(1,3))]:
            for x,y in product(combinations_with_replacement(times,n),repeat=2):
                for c in cs:compare(fun,(x,y),c,6,stats)
        # Boundary examples covering an interior extreme failure, an omitted
        # index on either side, and both orders of single vs spacing strength.
        for x,y,c,H in [
            ((2,3,10,11,12,14),(1,6,9,9,10,16),3,15),
            ((4,6,7,8,13,15,15,15),(3,4,9,10,11,12,15,15),3,14),
            ((5,5,5,29,34,38,38,38,40),(3,4,22,24,25,26,39,40,40),5,39),
            ((2,5,7,7,11,24,24),(2,3,5,16,18,19,23),2,23),
            ((3,4,11,12,20,28,29,29,29),(3,14,16,17,19,23,23,29,29),3,28),
            ((1,3,8,8,8,11),(1,4,6,8,9,10),1,10),
        ]:
            compare(fun,(x,y),c,H,stats)
            compare(fun,(y,x),c,H,stats)
    assert all(stats[k]>0 for k in ('residuals','spacing_above_single','single_above_spacing','overlap_shortfall','H-','H'))
    print('PASS all-margin caps, direct subset enumeration',dict(stats))

if __name__=='__main__':
    import sys
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('frontier.cpp'))

if __name__=='__main__':
    from capacity import shifts,reachable,bracket
    from itertools import combinations
    from math import gcd
    import random
    gen=random.Random(41)
    for _ in range(500):
        groups=[];sums={0}
        for which in range(2):
            vs=sorted(gen.randrange(-15,16)*10000+which for i in range(gen.randrange(1,10)))
            k=gen.randrange(len(vs)+1)
            groups.append(shifts(vs,k))
            sums={s+sum(t)-sum(vs[:k]) for t in combinations(vs,k) for s in sums}
        step=gcd(*(v for xs,k in groups for v in xs)) or 1
        bits=reachable(groups,step)
        assert bits==sum(1<<(s//step) for s in sums)
        for mid in range(max(sums)//step):
            want=(max(s//step for s in sums if s//step<=mid),min(s//step for s in sums if s//step>mid))
            assert bracket(bits,mid)==want
            for frac in (0,1,2,3):
                target=mid*4+frac
                assert min(abs(4*t-target) for t in bracket(bits,mid))==min(abs(4*(s//step)-target) for s in sums)
    print('PASS 500 two-list bitsets with complements and repeated weights')
