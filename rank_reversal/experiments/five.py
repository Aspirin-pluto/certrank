"""Independent fixed-deadline checks, using only raw profiles and the claims CSV."""
from bisect import bisect_right, bisect_left
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from functools import lru_cache
from itertools import accumulate, islice
from pathlib import Path
import re
import sys

# The search uses assertions for proof obligations. This must also hold
# when imported by case291.py, check_precision.py or check_paper.py.
if not __debug__:
    raise SystemExit("Enable Python assertions (remove -O and PYTHONOPTIMIZE).")

S=10**6; H=5000*S; E=60*S+1
ROOT = Path(__file__).resolve().parents[1]


def raw(root):
    """Read the two competition profiles independently of the search code."""
    columns = defaultdict(dict)
    with (root / 'data/raw/sc2026/scores.csv').open(newline='') as src:
        for rec in csv.DictReader(src):
            name = rec['solverid']
            if not name.endswith('[main]'):
                continue
            instance = rec['instanceid']
            score = Decimal(rec['score']) * S
            assert instance and instance not in columns[name]
            assert score == int(score)
            if rec['status'] in ('sat-verified', 'unsat-verified'):
                assert 0 <= score <= H and score == Decimal(rec['runtime']) * S
            else:
                assert score == 2*H
            columns[name][instance] = int(score)

    ids = sorted(set().union(*columns.values()))
    assert len(ids) == 400
    times = {2026: [[col[key] for key in ids] for _, col in sorted(columns.items())]}
    curves = []
    for line in (root / 'data/raw/sc2025/main-ALL.tex').read_text().splitlines():
        if not line.startswith(r'\addplot[color='):
            continue
        points = re.findall(r'\(([\d.]+),\s*(\d+)\)', line)
        endpoint, count = points.pop()
        assert Decimal(endpoint) * S == 2*H and int(count) == len(points)
        runs = []
        for time, index in points:
            score = Decimal(time) * S
            assert int(index) == len(runs) + 1
            assert 0 <= score <= H and score == int(score)
            runs.append(int(score))
        assert runs == sorted(runs)
        curves.append(runs + [2*H] * (400 - len(runs)))
    times[2025] = curves
    for y, c, num in [(2025, 22, 6676), (2026, 19, 4445)]:
        assert len(times[y]) == c and all(len(a) == 400 for a in times[y])
        assert sum(t <= H for a in times[y] for t in a) == num
    return times


def claims(root):
    """The first batch of fragmentation.csv contains one candidate per task at K."""
    with (root / 'audit/fragmentation.csv').open(newline='') as src:
        reader = csv.DictReader(src)
        fields = 'year i j p h k exact segments A_count B_count hidden_ids'.split()
        if reader.fieldnames != fields:
            raise ValueError('Unexpected fragmentation.csv header')
        rows = list(islice(reader, 72))
    keys = {(row['year'], row['i'], row['j'], row['p']) for row in rows}
    if len(keys) != 72 or any(None in row or None in row.values() for row in rows):
        raise ValueError('Expected 72 distinct complete claims at K')
    return rows


def inputs(row, times):
    yr,i,j,p,h,k,z,r=map(int,[row[x] for x in ('year','i','j','p','h','k','exact','segments')])
    p*=S
    a,b=times[yr][i],times[yr][j]
    def cost(a):return sum(t if t<=p else 2*p for t in a)
    if cost(a)>cost(b):a,b=b,a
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
    return g,f,p,h,z,r,[a[::-1],b,c,d[::-1]]

def splits(g,f,p,h,z,groups):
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


def unrestricted(groups,i,j,L,U):
    """Is a solved selection possible? Enumerate its next-smallest index."""
    a,b=groups[:2]
    sums=[list(accumulate([v[0] for v in g],initial=0)) for g in (a,b)]
    def go(i,j,l,r,L,U):
        M=sums[0][l+i]-sums[0][l]+sums[1][r+j]-sums[1][r]
        N=sums[0][-1]-sums[0][-1-i]+sums[1][-1]-sums[1][-1-j]
        if M>U or N<L or L+(M-L)%10000>U:return False
        if L<=M or N<=U:return True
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
def any_shorter(groups,i,j,l,m,L,U,cap):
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
        if not i+j:return L<=0<=U
        if r<(i>0)+(j>0) or len(a)<x+i or len(b)<y+j:return False
        M=X[0][x+i]-X[0][x]+X[1][y+j]-X[1][y]
        N=X[0][-1]-X[0][-1-i]+X[1][-1]-X[1][-1-j]
        if M>U or N<L:return False
        if r==1:
            w=windows(int(i==0),i+j)
            t=bisect_left(w,L,x if i else y)
            return t<len(w) and w[t]<=U
        for size in range(1,(i or j)+1):
            w=windows(int(i==0),size)
            if i:
                if r==2 and j and size!=i:continue
                if r==2 and not j and size==i:
                    ix=bisect_left(w,L,x)
                    if ix<len(w) and w[ix]<=U:return True
                    continue
                for pos in range(x,len(a)-i+1):
                    if w[pos]>U:break
                    if solve(i-size,j,pos+size+(size<i),y,r-1,L-w[pos],U-w[pos]):return True
            else:
                for pos in range(y,len(b)-j+1):
                    if w[pos]>U:break
                    if solve(0,j-size,x,pos+size+(size<j),r-1,L-w[pos],U-w[pos]):return True
        return False
    for k in range(i+1):
        # The first k positions of reversed A touch the fixed block.
        if solve(i-k,j,k+(k<i),0,cap-1,L-X[0][k],U-X[0][k]):return True
    return False
def fewer_windows(groups,h,u,v,cap):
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
        if any(x<=u and -y<=v for x,y in zip(X,Y)):return True
        if cap==1:continue
        for k in range(1,h):
            X,Y=windows(side,k)
            for other in range(side,2):
                R,T=windows(other,h-k)
                for pos,(x,y) in enumerate(zip(X,Y)):
                    start=pos+k+1 if other==side else 0
                    if bisect_left(T,-v-y,start)<bisect_right(R,u-x):return True
    return False

def audit(row, times):
    g,f,p,h,z,r,groups=inputs(row, times)
    assert all(v[4]%10000==0 for group in groups for v in group)
    ids = list(map(int, row['hidden_ids'].split()))
    hidden = set(ids)
    selected = [v for group in groups for v in group if v[3] in hidden]
    if not (0 < h == len(ids) == len(hidden) == len(selected)):
        raise ValueError('Expected h distinct hidden late records')
    leads = g - sum(v[0] for v in selected), f - sum(v[1] for v in selected)
    if min(leads) != z or z <= 400*S:
        raise ValueError('Witness fails the claimed ceiling or strict one-second margin')
    B=[]
    for j in (0,1):
        ranks={v[2] for v in selected if v[3]%2==j}
        B.append(sum(t-1 not in ranks for t in ranks))
    if sum(B) != r or B != [int(row['A_count']), int(row['B_count'])]:
        raise ValueError('Incorrect hidden block counts')
    assert not list(splits(g,f,p,h+1,400*S+1,groups))
    for (i,j,l,m),L,U,M,N in splits(g,f,p,h,z+1,groups):
        assert not unrestricted(groups,i,j,L,U)
    if r in [2,3]:assert not fewer_windows(groups,h,g-z,f-z,r-1)
    eligible=list(splits(g,f,p,h,z,groups))
    quant=[]
    for (i,j,l,m),L,U,M,N in eligible:
        if L+(M-L)%10000>U:continue
        quant.append(((i,j,l,m),L,U,L+(M-L)%10000))
        if r<=3:continue
        assert not any_shorter(groups,i,j,l,m,L,U,r-1)
    print(*[row[k] for k in ('year','i','j','p')],h,z,r,'overlap',len(eligible),'lattice',quant,'PASS',flush=True)


def main(root):
    times = raw(root)
    rows = claims(root)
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
    for row in sorted(rows,key=lambda x:-int(x['segments'])):
        audit(row, times)
    print("Verified 72 raw-log reversals, minimum one-second sizes, exact fixed-size ceilings and minimum block counts.")
    print("Minimum number of blocks, frequency:", sorted(Counter(int(row['segments']) for row in rows).items()))


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT)
