"""Check the single-solver restriction at the 60 s checkpoint and a 1 s margin.

Read the full count-maximising triples, conditional on the independently
checked equality k_c = k* for each pair. A single-solver solution hiding
h=m-k* records must occur at one of those triples. Test the two possible
solver allocations at every triple. In the later editions, two triples
need a one-entry test after the sufficient tests have failed.

As a control on Tails, also test all contiguous blocks on each solver
without requiring a first prefix to establish either win on its own.
The control is needed only on Tails misses, since Tails itself leaves a
single contiguous block. It evaluates both adverse leads directly at all
events and left limits, including the event H itself.
"""
import csv
from collections import Counter, defaultdict
from pathlib import Path
import sys
import numpy as np

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/'experiments'))
from profiles import S, H, cases
from sides import project, C

def rows(filename):
    with (ROOT/'results'/filename).open() as f:
        for r in csv.DictReader(f):
            key = tuple(int(r[f]) for f in ('year','i','j'))
            yield key, r

def single_status(cols, r, second):
    label = project(cols, r, second)
    if label != 'open' or r['year']<2025:
        return label
    # 2026 (16,17) requires just one early index. Test all choices.
    assert (r['year'],r['i'],r['j']) == (2026,16,17)
    assert not second and r['e']==1
    p, q, ell = r['p'],r['q'],C+1
    early, late = [], []
    for t in cols[r['first']]:
        if not C<t<=H:
            continue
        if t<=p-r['left_p']:
            early.append((2*p-t,t-ell))
        else:
            late.append((t if t<=q-r['left_q'] else 2*q)-ell)
    assert len(late)>=r['h']-1
    cost=sum(sorted(late)[:r['h']-1])
    hits=sum(x<=r['u'] and y+cost<=r['v'] for x,y in early)
    assert hits==3
    return 'one'

def block_optimum(cols, kstar, kt):
    n=len(cols[0])
    theta=n*S+1
    events=np.unique([30*S,C+1,H]+[t for row in cols for t in row if 30*S<=t<=H])
    # At the left limit, compare the integer solve times with z-1.
    z=np.repeat(events,2)[1:][:,None]
    use=z-(np.arange(len(z))%2)[:,None]
    col=np.array(cols)
    costs=np.where(col[None,:,:]<=use[:,None,:],col[None,:,:],2*z[:,None,:]).sum(axis=2)
    G=costs[:,1]-costs[:,0]
    m=sum(C<t<=H for a in cols for t in a)
    best=m+1
    for f in (0,1):
        g=G if not f else -G
        sites=np.where((use[:,0]>=C+1)&(np.abs(g)>=theta))[0]
        t=np.array(sorted(j for j in cols[f] if C<j<=H))[None,:]
        site,p=use[sites,:],z[sites,:]
        observed=np.where(t<=site,t,2*p)
        own=np.where(site==H,H,2*p)-observed
        opp=observed-(C+1)
        A=g[sites]-theta
        B=-g[sites]-theta
        x=np.pad(own.cumsum(axis=1),((0,0),(1,0)))
        y=np.pad(opp.cumsum(axis=1),((0,0),(1,0)))
        for k in range(kstar, kt+1):
            h=m-k
            if h>t.size:
                continue
            if h==0:
                best=min(best,k)
                break
            own_ok=((x[:,h:]-x[:,:-h])<=A[:,None]).any(axis=0)
            opp_ok=((y[:,h:]-y[:,:-h])<=B[:,None]).any(axis=0)
            if np.any(own_ok & opp_ok):
                best=min(best,k)
                break
    assert kstar<=best<=kt
    return best

def main():
    opt={}
    for filename in ('compare.csv','heldout_exact.csv'):
        for k,r in rows(filename):
            if r.get('initial_signs','0')=='0':
                opt[k]=int(r['free']),int(r['tails'])
    triples=defaultdict(list)
    for filename in ('interval_sites.csv','frozen_triples.csv'):
        for k,r in rows(filename):
            if k[0]==20260:
                continue
            t={s:int(r[s]) for s in ('year','i','j','first','p','q','left_p','left_q','u','v','e','h','d','m','bound')}
            assert t['m']-t['h']==t['bound']==opt[k][0]
            triples[k].append(t)
    assert triples.keys()==opt.keys() and len(opt)==318
    checks=Counter()
    seen=set()
    for k,names,cols in cases():
        if k not in triples:
            continue
        seen.add(k)
        kstar,kt=opt[k]
        single=[]
        for second in (0,1):
            labels={single_status(cols,r,second) for r in triples[k]}
            possible=bool(labels & {'middle','extreme','spacing','one'})
            assert possible or labels<={'disjoint','capacity'}
            single.append(possible)
        assert not single[1]
        if kstar==kt:
            assert single[0]
            label='Tails'
        else:
            kb=block_optimum(cols,kstar,kt)
            if not single[0]:
                assert kb>kstar
                label='both solvers necessary'
            elif kb>kstar:
                label='one solver sufficient, no optimal contiguous block'
            else:
                label='an optimal contiguous block exists'
            print(k, 'Tails / best block / optimum', kt,kb,kstar,label)
        checks[('2021-24' if k[0]<2025 else '2025-26',label)]+=1
    assert set(opt)==seen
    for key,val in sorted(checks.items()):
        print(key,val)
    assert checks[('2021-24','both solvers necessary')]==8
    assert checks[('2025-26','both solvers necessary')]==2
    assert checks[('2021-24','an optimal contiguous block exists')]==1
    assert checks[('2025-26','an optimal contiguous block exists')]==0

if __name__=='__main__':
    main()
