"""Exact fixed-deadline ceilings with lower endpoint 60.01 s.

Run python -B cent.py /path/to/rank_reversal, using Python 3.11 or later.
The raw profiles supply times. From the first 72 rows of audit/fragmentation.csv,
only keys and proposed sizes enter the search. Original ceilings and numbers
of blocks are copied to the output for comparison after solving.

Lead and ceiling values are integer microseconds summed over 400 instances.
Ranks are one-based within each solver's late successes in solve order.
The script writes audit/cent.csv. No external dependencies.
"""
from pathlib import Path
import csv,re,sys
from decimal import Decimal
from functools import lru_cache
from itertools import accumulate
from collections import Counter,defaultdict
from bisect import bisect_right, bisect_left
S=10**6; H=5000*S; E=60*S+10000

if not __debug__:
    raise SystemExit("Run Python with assertions enabled.")
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]


def raw():
    columns=defaultdict(dict)
    with (root/'data/raw/sc2026/scores.csv').open() as src:
        for rec in csv.DictReader(src):
            name=rec['solverid']
            if not name.endswith('[main]'):continue
            t=int(Decimal(rec['score'])*S)
            if t<=H:assert t==Decimal(rec['runtime'])*S
            else:assert t==2*H
            columns[name][rec['instanceid']]=t
    times={2026:[list(map(c.get,sorted(c))) for _,c in sorted(columns.items())]}
    curves=[]
    for line in (root/'data/raw/sc2025/main-ALL.tex').read_text().splitlines():
        if not line.startswith(r'\addplot[color='):continue
        runs=[int(Decimal(x)*S) for x in re.findall(r'\(([\d.]+),\s*\d+\)',line)]
        assert runs.pop()==2*H
        curves.append(runs+[2*H]*(400-len(runs)))
    times[2025]=curves
    for y,c,num in [(2025,22,6676),(2026,19,4445)]:
        assert len(times[y])==c and all(len(a)==400 for a in times[y])
        assert sum(t<=H for a in times[y] for t in a)==num
    assert all(t%10_000==0 for cols in times.values() for a in cols for t in a)
    return times

times=raw()
def inputs(row):
    yr,i,j,p,h,k=(int(row[x]) for x in ('year','i','j','p','h','k'))
    p*=S
    a,b=times[yr][i],times[yr][j]
    def cost(a):return sum(t if t<=p else 2*p for t in a)
    if cost(a)>cost(b):a,b=b,a;i,j=j,i
    g=cost(b)-cost(a);f=sum(a)-sum(b)
    assert g>400*S and f>400*S
    groups=[]
    for side,col in enumerate((a,b)):
        late=sorted((t,2*idx+side) for idx,t in enumerate(col) if E<=t<=H)
        rec=[]
        for rank,(t,ident) in enumerate(late,1):
            val=t if t<=p else 2*p
            x,y=(val-E,H-t) if side else (2*p-val,t-E)
            rec.append((x,y,rank,ident,t))
        count=sum(t<=p for t,_ in late)
        groups.extend([rec[:count],rec[count:]])
    a,c,b,d=groups
    assert len(a+b+c+d)==k+h
    return g,f,p,h,i,j,[a[::-1],b,c,d[::-1]]

def splits(g,f,p,h,z,groups):
    # a,b are the two groups already solved at p. Their individual x+y
    # are constant within solver. Post-p groups c,d have fixed x, so
    # choosing smallest y there gives the widest feasible target [L,U].
    a,b,c,d=groups
    X=[list(accumulate((x[0] for x in t),initial=0)) for t in (a,b)]
    Y=[list(accumulate((x[1] for x in t),initial=0)) for t in (c,d)]
    for i in range(min(h,len(a))+1):
        if X[0][i]>g-z:break
        for j in range(min(h-i,len(b))+1):
            M=X[0][i]+X[1][j]
            if M>g-z:break
            N=X[0][-1]-X[0][-1-i]+X[1][-1]-X[1][-1-j]
            for l in range(max(0,h-i-j-len(d)),min(len(c),h-i-j)+1):
                m=h-i-j-l
                U=g-z-m*(2*p-E)
                if M>U:continue
                L=i*(2*p-E)+j*(H-E)+Y[0][l]+Y[1][m]+z-f
                if max(M,L)<=min(N,U):yield (i,j,l,m),L,U,M,N
with (root/'audit/fragmentation.csv').open() as src:
    rows=list(csv.DictReader(src))[:72]
def unrestricted(groups,i,j,L,U):
    """Is a solved selection possible? Enumerate its next-smallest index."""
    a,b=groups[:2]
    sums=[list(accumulate([v[0] for v in g],initial=0)) for g in (a,b)]
    def go(i,j,l,r,L,U):
        M=sums[0][l+i]-sums[0][l]+sums[1][r+j]-sums[1][r]
        N=sums[0][-1]-sums[0][-1-i]+sums[1][-1]-sums[1][-1-j]
        if M>U or N<L or L+(M-L)%10000>U:return False
        if L<=M or N<=U:return True
        if (i+j)==1:
            T=a if i else b
            y=bisect_left(T,(L,),l if i else r)
            return y<len(T) and T[y][0]<=U
        if i:
            for pos in range(l,len(a)-i+1):
                v=a[pos][0]
                if go(i-1,j,pos+1,r,L-v,U-v):return True
        elif j:
            for pos in range(r,len(b)-j+1):
                v=b[pos][0]
                if go(i,j-1,l,pos+1,L-v,U-v):return True
        return False
    return go(i,j,0,0,L,U)
def exact(g,f,p,h,groups):
    # Without any candidate list, use the interval estimate to bound the
    # ceiling, then search on the centisecond grid.
    demand=400*S+1
    bounds=list(splits(g,f,p,h,demand,groups))
    def cap(record):
        quota,L,U,M,N=record
        return (demand+min(U-M,N-L,(U-L)//2))//10000
    bounds.sort(key=cap,reverse=True)
    def works(t):
        offset=t*10000-demand
        for rec in bounds:
            if cap(rec)<t:break
            (i,j,l,m),L,U,M,N=rec
            if unrestricted(groups,i,j,L+offset,U-offset):return True
        return False
    right=cap(bounds[0])
    if works(right):return right*10000
    left=demand//10000+1
    assert works(left)
    while left+1<right:
        t=(left+right)//2
        if works(t):left=t
        else:right=t
    return left*10000
def solve_windows(groups,i,j,l,m,L,U,cap):
    # For these data the post-p omissions are forced and occupy the
    # earliest l positions of A. A's solved list is reversed, so a prefix
    # touches this run. All remaining blocks lie strictly away from it.
    a,b,c,d=groups
    assert l and m==0
    assert l==len(c) or c[l][1]-c[l-1][1]>U-L
    X=[list(accumulate([v[0] for v in g],initial=0)) for g in (a,b)]
    @lru_cache(None)
    def windows(side,length):
        seq=X[side]
        return [v-w for v,w in zip(seq[length:],seq)]
    def solve(i,j,x,y,r,L,U):
        if not i+j:return [] if L<=0<=U else None
        if r<(i>0)+(j>0) or len(a)<x+i or len(b)<y+j:return None
        M=X[0][x+i]-X[0][x]+X[1][y+j]-X[1][y]
        N=X[0][-1]-X[0][-1-i]+X[1][-1]-X[1][-1-j]
        if M>U or N<L:return None
        if r==1:
            w=windows(int(i==0),i+j)
            t=bisect_left(w,L,x if i else y)
            return (a if i else b)[t:t+i+j] if t<len(w) and w[t]<=U else None
        for size in range(1,(i or j)+1):
            w=windows(int(i==0),size)
            if i:
                if r==2 and j and size!=i:continue
                if r==2 and not j and size==i:
                    ix=bisect_left(w,L,x)
                    if ix<len(w) and w[ix]<=U:return a[ix:ix+size]
                    continue
                for pos in range(x,len(a)-i+1):
                    if w[pos]>U:break
                    rest=solve(i-size,j,pos+size+(size<i),y,r-1,L-w[pos],U-w[pos])
                    if rest is not None:return a[pos:pos+size]+rest
            else:
                for pos in range(y,len(b)-j+1):
                    if w[pos]>U:break
                    rest=solve(0,j-size,x,pos+size+(size<j),r-1,L-w[pos],U-w[pos])
                    if rest is not None:return b[pos:pos+size]+rest
        return None
    for k in range(i+1):
        # The first k positions of reversed A touch the fixed block.
        rest=solve(i-k,j,k+(k<i),0,cap-1,L-X[0][k],U-X[0][k])
        if rest is not None:return a[:k]+c[:l]+rest
    return None
def direct(groups,h,u,v,cap):
    """Direct enumeration for one or two blocks on unrestricted sorted lists."""
    a,b,c,d=groups
    # Reverse A, so both lists have rising x and falling y.
    sides=[c[::-1]+a,b+d[::-1]]
    prefixes=[tuple(list(accumulate((record[q] for record in side),initial=0))
                    for q in [0,1]) for side in sides]
    @lru_cache(None)
    def windows(s,k):
        X,Y=prefixes[s]
        dx=[x-y for x,y in zip(X[k:],X)]
        negdy=[y-x for x,y in zip(Y[k:],Y)]
        assert dx==sorted(dx) and negdy==sorted(negdy)
        return dx,negdy
    for side in [0,1]:
        X,Y=windows(side,h)
        for pos,(x,y) in enumerate(zip(X,Y)):
            if x<=u and -y<=v:return sides[side][pos:pos+h]
        if cap==1:continue
        for k in range(1,h):
            X,Y=windows(side,k)
            for other in range(side,2):
                R,T=windows(other,h-k)
                for pos,(x,y) in enumerate(zip(X,Y)):
                    start=pos+k+1 if other==side else 0
                    ip=bisect_left(T,-v-y,start)
                    if ip<bisect_right(R,u-x):return sides[side][pos:pos+k]+sides[other][ip:ip+h-k]
    return None

def minimum(g,f,p,h,z,groups):
    for cap in [1,2]:
        answer=direct(groups,h,g-z,f-z,cap)
        if answer is not None:return cap,answer
    options=list(splits(g,f,p,h,z,groups))
    for cap in range(3,h+1):
        for (i,j,l,m),L,U,M,N in options:
            answer=solve_windows(groups,i,j,l,m,L,U,cap)
            if answer is not None:return cap,answer
    raise AssertionError("No minimum found.")
def result(row):
    g,f,p,h,A,B,groups=inputs(row)
    assert all(v[4]%10000==0 for group in groups for v in group)
    assert not list(splits(g,f,p,h+1,400*S+1,groups))
    z=exact(g,f,p,h,groups)
    # Exclude an improvement even of one total microsecond independently
    # of the binary search and the block-restricted witness.
    for (i,j,l,m),L,U,M,N in splits(g,f,p,h,z+1,groups):
        assert not unrestricted(groups,i,j,L,U)
    cap,answer=minimum(g,f,p,h,z,groups)
    assert len(set(answer))==len(answer)==h
    leads=g-sum(v[0] for v in answer), f-sum(v[1] for v in answer)
    assert min(leads)==z>400*S
    # Replay the two extremal completions directly on all raw records.
    hidden={t[3] for t in answer}
    def adverse(side,col,deadline,winning):
        def price(row,time):
            if 2*row+side in hidden:
                time=H if side==winning else E
            return time if time<=deadline else 2*deadline
        return sum(price(index,t) for index,t in enumerate(col))
    a,b=times[int(row['year'])][A],times[int(row['year'])][B]
    assert leads==(adverse(1,b,p,0)-adverse(0,a,p,0),adverse(0,a,H,1)-adverse(1,b,H,1))
    ranks=[sorted(t[2] for t in answer if t[3]%2==side) for side in range(2)]
    counts=[sum(t-1 not in side for t in side) for side in ranks]
    assert sum(counts)==cap
    info={k:int(row[k]) for k in ('year','i','j','p','h','k')}
    def fmt(L):return ' '.join(str(t) for t in L)
    old,r=int(row['exact']),int(row['segments'])
    assert z>=old
    return dict(**info,A=A,B=B,ell=E,old_ceiling=old,ceiling=z,delta=z-old,old_segments=r,segments=cap,
                lead_p=leads[0],lead_q=leads[1],A_count=counts[0],B_count=counts[1],
                A_ranks=fmt(ranks[0]),B_ranks=fmt(ranks[1]),hidden_ids=fmt(sorted(t[3] for t in answer)))
if __name__=='__main__':
    keys=set()
    for year,cols in times.items():
        for p in [1000,2500]:
            cost=[sum(t if t<=p*S else 2*p*S for t in col) for col in cols]
            for i in range(len(cols)):
                for j in range(i+1,len(cols)):
                    early=cost[i]-cost[j]
                    late=sum(cols[i])-sum(cols[j])
                    if early*late<0 and min(abs(early),abs(late))>400*S:
                        keys.add((year,i,j,p))
    assert len(keys)==len(rows)==72
    assert keys=={tuple(int(row[k]) for k in ('year','i','j','p')) for row in rows}
    results=[]
    for row in rows:
        print(*(row[k] for k in ('year','i','j','p')),end=' ',flush=True)
        ans=result(row)
        print(ans['ceiling'],ans['old_segments'],ans['segments'],flush=True)
        results.append(ans)
    with (root/'audit/cent.csv').open('w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(results[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
    print('PASS all 72 minimum one-second budgets, ceilings, witnesses and minimum block counts')
    print('Counts',sorted(Counter(r['segments'] for r in results).items()))
    print('Ceiling changes',sum(r['delta']!=0 for r in results))
    print('Block count changes')
    for r in results:
        if r['segments']!=r['old_segments']:print(*(r[k] for k in ('year','i','j','p','old_segments','segments')))
