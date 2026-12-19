"""Independent pointwise integer searches at selected all-margin boundaries.

Run from the supplement root: python -B experiments/check_examples.py --workers 2.
theta is the least allowed total lead, in microsecond ticks, so its margin is
(theta-1)/(n*10^6) seconds per instance. Bands are low < theta <= high.
The optimizer receives neither band information nor predicted counts.
At five points a fixed candidate and an independent rounding bound replace
the search. Each p,q is a numerator with denominator 801 in microseconds.
IDs in hidden are 2*row+side, with side=0 for solver i and 1 for solver j.
"""
import argparse,csv,os,sys,subprocess,tempfile
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from functools import lru_cache
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'par2'))
import par2_exact as ex
from profiles import load
S,H=10**6,5000*10**6

def select(path):
    classes=defaultdict(list)
    with path.open() as f:
        for d in csv.DictReader(f):
            d={k:int(d[k]) for k in ('year','i','j','c','m','h','low','high','exact','extreme','spacing','overlap')}
            if d['year'] in (2025,2026) and d['c'] in (60,300):
                classes[d['year'],d['c']].append(d)
    for y,c in sorted(classes):
        rows=classes[y,c]
        chosen=[max(rows,key=lambda t:t['high']-t['exact']),
                max((t for t in rows if t['exact']>t['low']),key=lambda t:t['high']-t['exact']),
                max(rows,key=lambda t:t['spacing']-t['extreme'])]
        chosen.extend(t for t in rows if y==2026 and c==60 and
                      ((t['i'],t['j'])==(9,10) or (t['i'],t['j'],t['h'])==(0,1,8)))
        # Also replay a point of greatest observed underestimation per cohort.
        index,point={(2025,60):((13,17),21705980000),
                     (2025,300):((13,17),21705980000),
                     (2026,60):((9,10),3100000001),
                     (2026,300):((9,10),4800000001)}[y,c]
        chosen.extend(t for t in rows if (t['i'],t['j'])==index and t['low']<point<=t['high'])
        seen=set()
        for t in chosen:
            band=(y,c,t['i'],t['j'],t['h'])
            if band in seen:continue
            seen.add(band)
            points={t['low']+1,t['high'],t['exact'],t['exact']+1}
            if (t['i'],t['j'],t['h'])==(0,1,8) or t['spacing']>t['extreme']:
                for key in ('spacing','overlap','extreme'):
                    points.update([t[key],t[key]+1])
            if (t['i'],t['j'])==index:points.add(point)
            for theta in sorted(points):
                if t['low']<theta<=t['high']:
                    yield t,theta

@lru_cache(maxsize=2)
def track(y):return load(y)[2]

def edge_certificate(x,y,h):
    """Refute h hidden entries without search on the tight 2026 (0,1) edge.

    In centisecond units each rounded loss rises by at most one tick.
    If the sum bound is tight, both rounded budgets must be exhausted.
    Their individual rounding errors can then disprove attainability.
    """
    unit=10_000
    def round_up(mat):
        inc=(-mat[:,1:])%unit
        assert (inc<=1).all()
        return ((mat[:,0]+h)//unit, (mat[:,1:]+inc)//unit, inc)
    X,A,I=round_up(x)
    Y,B,_=round_up(y)
    for U,a,delta,cap in zip(X,A,I,x[:,0]):
        if np.sort(a)[:h].sum()>U:
            continue
        for V,b in zip(Y,B):
            if np.sort(b)[:h].sum()>V:
                continue
            # Every weighted lower bound is necessary for a size-h set.
            if any(np.sort(i*a+j*b)[:h].sum()>i*U+j*V
                   for i,j in ((1,1),(1,2),(2,1),(1,3),(3,1),(1,4),(4,1))):
                continue
            zero=(a==0)
            t=b[zero].min()
            d=(a+b)[~zero].min()
            # At most one zero-x entry fits. Including it is the cheapest
            # possibility for the combined budget.
            assert 2*t>V and t<d
            if t+(h-1)*d>U+V:
                continue
            assert t+(h-1)*d==U+V
            possible=(zero & (b==t)) | (~zero & (a+b==d))
            # All chosen entries belong to 'possible'. Even crediting all
            # available x rounding errors fails to attain the original cap.
            assert U*unit-delta[possible].sum()>cap


def solve(args):
    t,theta=args
    y,i,j,c=(t[k] for k in ('year','i','j','c'))
    tab=track(y)[:,[i,j]]
    lo,hi=ex.release(tab,c*S)
    ids=np.flatnonzero((lo<hi).ravel())
    grid=ex.knots(tab,lo,hi)
    h=np.r_[grid,grid[1:]]
    left=(np.arange(len(h))>=len(grid)).astype(np.int64)
    cutoff=h-left
    def scores(v):return np.where(v.ravel()<=cutoff[:,None],v.ravel(),2*h[:,None])
    out=scores(tab)
    observed=out[:,1::2].sum(axis=1)-out[:,0::2].sum(axis=1)
    late=out[:,ids]
    a=scores(hi)[:,ids]-late
    b=late-scores(lo)[:,ids]
    def side(s):
        g=observed*(1-2*s)
        z=np.flatnonzero(g>=theta)
        z=z[np.argsort(2*h[z]-left[z])]
        cost=np.where(ids%2==s,a[z],b[z])
        return z,np.column_stack([g[z]-theta,cost])
    p,x=side(0);q,y1=side(1)
    special=(y,c,i,j)==(2026,60,0,1) and 16_647_900_000<=theta<=16_801_290_000
    if special:
        # Reproducible witness + upper certificate for this difficult edge.
        meta=(int(np.flatnonzero(cutoff[p]==3_426_469_999)[0]),
              int(np.flatnonzero(cutoff[q]==4_793_129_999)[0]))
        hidden=np.flatnonzero(np.isin(ids,[44,483,537,262,202,186,86,22]))
        assert len(hidden)==8
        if any(mat[k,1+hidden].sum()>mat[k,0] for k,mat in zip(meta,(x,y1))):
            hidden=hidden[ids[hidden]!=262]
        hstar=len(hidden)
        edge_certificate(x,y1,hstar+1)
    else:
        hstar,hidden,meta=ex.solve(x,y1,-1)
        assert hidden is not None
        assert ex.solve(x[::-1],y1[::-1],hstar)[0]==hstar
    chosen=np.delete(ids,hidden)
    lo.flat[chosen]=hi.flat[chosen]=tab.flat[chosen]
    for s,v in enumerate((p[meta[0]],q[meta[1]])):
        z=h[v]*801-left[v]
        def total(r):
            a=r*801
            return np.where(a<=z,a,2*z).sum()
        assert total(lo[:,1-s])-total(hi[:,s])>(theta-1)*801
    assert len(ids)==t['m'] and ((hstar==t['h'])==(theta<=t['exact'])) and hstar<=t['h'],(t,theta,hstar)
    return dict(year=y,i=i,j=j,c=c,h=t['h'],theta=theta,count=t['m']-t['h'],optimum=len(chosen),
                excess=t['h']-hstar,rounding_proof=int(special),p=int(h[p[meta[0]]]*801-left[p[meta[0]]]),
                q=int(h[q[meta[1]]]*801-left[q[meta[1]]]),
                hidden=" ".join(map(str,sorted(ids[hidden]))))

def run(path,out,workers):
    cases=list(select(path))
    print('Boundary cases',len(cases),flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        src=ROOT/'par2/par2_search.cpp'
        lib=str(Path(tmp)/'exact.so')
        subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-shared','-fPIC',str(src),'-o',lib],check=True)
        with ProcessPoolExecutor(workers,initializer=ex.init,initargs=(lib,)) as pool:
            rows=[]
            with out.open('w',newline='') as f:
                for r in pool.map(solve,cases):
                    if not rows:
                        w=csv.DictWriter(f,fieldnames=list(r))
                        w.writeheader()
                    rows.append(r)
                    w.writerow(r)
                    f.flush()
    for y in (2025,2026):
        for c in (60,300):
            t=[r for r in rows if r['year']==y and r['c']==c]
            print(y,c,len(t),Counter(r['excess'] for r in t),'maximum among checks',{k:v for k,v in max(t,key=lambda d:d['excess']).items() if k!='hidden'})
    print('PASS independent integer searches and strict replays')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    a=argparse.ArgumentParser()
    a.add_argument('--workers',type=int,default=2)
    a.add_argument('--bands',type=Path,default=ROOT/'results/bands.csv')
    a.add_argument('--out',type=Path,default=ROOT/'results/boundary_checks.csv')
    args=a.parse_args()
    run(args.bands,args.out,args.workers)
