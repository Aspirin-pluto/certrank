"""Is ceil(min LP) equal to k*? Paired tests at k*-1, with proof objects.

An infeasibility proof is a binary partition of the site pairs. Each leaf
has a separating nonnegative weight vector. A feasibility witness is the
convex combination of two k-sets. All dot products fit Python integers.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse, csv, gzip, json
from math import gcd
import numpy as np
from window_round import ROOT, cases, problem


def cut(x,y,r,s,k):
    """Return either a strict separating normal or two endpoints
    of a segment intersecting the demand quadrant (endpoints can coincide).
    """
    def top(u,v):
        if (u*int(x.max())+v*int(y.max())) < 2**63:
            w=u*x+v*y
        else:
            w=u*x.astype(object)+v*y.astype(object)
        ids=np.argpartition(w,len(x)-k)[-k:] if k else np.arange(0)
        return int(x[ids].sum()),int(y[ids].sum()),sorted(map(int,ids))
    if k and int(np.partition(x+y,len(x)-k)[-k:].sum())<r+s:
        return [1,1]
    a=top(1,0)
    if a[0]<r:return [1,0]
    if a[1]>=s:return [a[2],a[2],1,1]
    b=top(0,1)
    if b[1]<s:return [0,1]
    if b[0]>=r:return [b[2],b[2],1,1]
    while True:
        u,v=b[1]-a[1],a[0]-b[0]
        assert u>0 and v>0
        # At x=r the segment between b and a may already reach the target.
        if u*a[0]+v*a[1]>=u*r+v*s:
            num=r-b[0]
            g=gcd(num,v)
            return [a[2],b[2],num//g,v//g]
        c=top(u,v)
        if u*c[0]+v*c[1]<u*r+v*s:
            g=gcd(u,v)
            return [u//g,v//g]
        if c[0]>=r and c[1]>=s:return [c[2],c[2],1,1]
        if c[0]<r:b=c
        else:a=c


def extract(data,k):
    ids,h,left,(L,X,P,ix),(N,Y,Q,iy)=data
    def side(gain,slack):
        cache={}
        def f(a,b):
            if (a,b) not in cache:
                u=gain[a:b].min(axis=0)
                cache[a,b]=(u,int(u.sum())-int(slack[a:b].max())+1)
            return cache[a,b]
        return f
    first=side(X,P)
    second=side(Y,Q)
    stack=[(0,len(P),0,len(Q))]
    nodes=[]
    while stack:
        a,b,c,d=stack.pop()
        x,r=first(a,b)
        y,s=second(c,d)
        decision=cut(x,y,r,s,k)
        if len(decision)==2:
            nodes.append(decision)
        elif b-a==d-c==1:
            return dict(segment=[a,c,*decision])
        elif b-a>=d-c:
            e=(a+b)//2
            stack.extend([(e,b,c,d),(a,e,c,d)])
            nodes.append('p')
        else:
            e=(c+d)//2
            stack.extend([(a,b,e,d),(a,b,c,e)])
            nodes.append('q')
    return dict(exclusion=nodes)


def verify(data,k,proof):
    """Verify all leaves without calling the search or weighted-sum oracle."""
    ids,h,left,(L,X,P,ix),(N,Y,Q,iy)=data
    if 'segment' in proof:
        a,b,first,second,t,D=proof['segment']
        assert 0<=a<len(P) and 0<=b<len(Q) and 0<=t<=D and D>0
        assert all(len(set(Z))==len(Z)==k and all(0<=j<len(ids) for j in Z)
                   for Z in (first,second))
        for row,base in ((X[a],L[a]),(Y[b],N[b])):
            v=lambda Z:sum(int(row[j]) for j in Z)
            assert t*v(first)+(D-t)*v(second)+D*int(base)>=D
        return
    stack=[(0,len(X),0,len(Y))]
    for node in proof['exclusion']:
        a,b,c,d=stack.pop()
        if node=='p':
            e=(a+b)//2
            assert a<e<b
            stack.extend([(e,b,c,d),(a,e,c,d)])
        elif node=='q':
            e=(c+d)//2
            assert c<e<d
            stack.extend([(a,b,e,d),(a,b,c,e)])
        else:
            u,v=node
            assert u>=0 and v>=0 and u+v>0
            x=X[a:b].min(axis=0)
            y=Y[c:d].min(axis=0)
            # A hidden mass m-k has weighted loss at least the sum of
            # the m-k smallest coefficients, even with fractional rows.
            losses=sorted(u*int(g)+v*int(f) for g,f in zip(x,y))
            assert sum(losses[:len(ids)-k]) > u*(int(max(P[a:b]))-1)+v*(int(max(Q[c:d]))-1)
    assert not stack


def independent_problem(cols):
    # Start again from raw strings parsed by the separate certificate checker.
    # Build the whole-table leads by the jump sweep and the per-record losses
    # from direct PAR-2 costs, without calling window_round.problem.
    import sys
    sys.path.insert(0,str(ROOT/'par2'))
    from check_witnesses import sweep, C, H, T
    curve=sweep(*cols)
    flat=np.asarray(cols,dtype=np.int64).T.ravel()
    ids=np.flatnonzero((flat>C)&(flat<=H))
    times=flat[ids]
    def side(w):
        selected=[(h,left,g if w==0 else -g) for (h,left),g in curve.items()
                  if (g if w==0 else -g)>T]
        h,left,lead=map(np.array,zip(*selected))
        def score(t):
            solved=(t<h[:,None])|((t==h[:,None]) & ~left[:,None])
            return np.where(solved,t,2*h[:,None])
        actual=score(times)
        losses=np.where(ids%2==w,score(H)-actual,actual-score(C+1))
        slack=lead-T
        return slack-losses.sum(axis=1),losses,slack,None
    return ids,None,None,side(0),side(1)


def evaluate(item):
    z,row,stored=item
    year,i,j,t=z
    data=problem(t) if stored is None else independent_problem(t)
    k=row['free']-1
    assert k>=0
    proof=extract(data,k) if stored is None else stored
    verify(data,k,proof)
    gap=int('segment' in proof)
    values=[year,i,j,row['free'],row['free']-gap,row['rounded'],gap,row['rounded']-row['free']]
    assert values[-1] in (0,1) and sum(values[-2:])<=1
    return values,proof


def main(args):
    path=ROOT/'results'
    fields='year i j free ceiling rounded gap excess'.split()
    rows={}
    with (path/'paired.csv').open() as f:
        for row in csv.DictReader(f):
            if row['initial_signs']=='0':
                row={n:int(v) for n,v in row.items()}
                rows[tuple(row[n] for n in fields[:3])]=row
    assert len(rows)==280
    obj=path/'last_record.json.gz'
    table=path/'last_record.csv'
    stored={} if args.make else json.loads(gzip.decompress(obj.read_bytes()))
    key=lambda z:'-'.join(map(str,z[:3]))
    if args.make:
        tasks=((z,rows[z[:3]],None) for z in cases() if z[:3] in rows)
    else:
        import sys
        sys.path.insert(0,str(ROOT/'par2'))
        from check_witnesses import read
        tasks=(((*k,cols),rows[k],stored[key(k)]) for k,_,cols in read(ROOT) if k in rows)
    proofs={}
    results=[]
    with ProcessPoolExecutor(args.workers) as pool:
        for values,proof in pool.map(evaluate,tasks):
            results.append(values)
            proofs[key(values)]=proof
    assert len(results)==len(proofs)==len(rows)
    with table.open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(fields)
        writer.writerows(results)
    if args.make:
        obj.write_bytes(gzip.compress(json.dumps(proofs,separators=(',',':')).encode(),mtime=0))
    else:assert proofs==stored
    for y in (2021,2022,2023,2024,0):
        groups=[row for row in results if not y or row[0]==y]
        print('year',y,'N',len(groups),'gap',sum(w[-2] for w in groups),'excess',sum(w[-1] for w in groups))
    print('Verified LP evidence for',len(results),'pairs.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--make',action='store_true',help='recompute and replace proof objects')
    parser.add_argument('--workers',type=int,default=3)
    main(parser.parse_args())
