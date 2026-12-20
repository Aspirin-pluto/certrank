"""Fixed-size Horizon certificates from the 60 joint comparisons at one second.

Run python -B experiments/horizon_budget.py. All arithmetic before reporting
uses integer microseconds. Both wins are strict, so reported upper endpoints
are excluded. A block may start at any rank in either solver's late times.
Its prefix need not force either win on its own. No other times are hidden.
A nonpositive signed lead fails even at a zero margin. For an
independent check at each optimal cap and the next tick, use --verify.
"""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
import numpy as np

from profiles import ROOT, load, S, H

START, C = 30*S, 60*S
ONE = 400*S


def rows(name):
    with (ROOT/'results'/name).open(newline='') as f:
        for row in csv.DictReader(f):
            yield {k:int(v) for k,v in row.items()}


def key(row):
    return row['year'], row['i'], row['j']


def limits(v):
    # Enumerate the observed events and both score limits at every interior
    # event. The last entry is the sole horizon event. H- is still earlier.
    knots = np.unique(np.r_[START,C+1,H,v.ravel()])
    knots = knots[(knots >= START) & (knots <= H)]
    z = np.r_[knots[:-1],knots[1:],H]
    left = np.r_[np.zeros(len(knots)-1,dtype=int),np.ones(len(knots)-1,dtype=int),0]
    cut = z-left
    assert z[-1] == H and cut[-1] == H and max(cut[:-1]) < H
    def scores(x):
        x = np.sort(x)
        pre = np.r_[0,x.cumsum()]
        k = np.searchsorted(x,cut,side='right')
        return pre[k]+2*z*(len(x)-k)
    leads = scores(v[:,1])-scores(v[:,0])
    leads[-1] *= -1
    assert leads[-1] > ONE and max(leads[:-1]) > ONE
    return z,cut,leads


def block_caps(v,h):
    # Column 0 must win before H, column 1 at H.
    z,cut,leads=limits(v)
    block = None
    prefix = None
    for x in (0,1):
        t = np.sort(v[(C < v[:,x]) & (v[:,x] <= H),x])
        if len(t) < h:
            continue
        # Each row represents a scoring site, each column one late solve.
        observed = np.where(t[None,:] <= cut[:,None],t[None,:],2*z[:,None])
        high = np.where(H <= cut,H,2*z)
        low = np.where(C+1 <= cut,C+1,2*z)
        own = (np.arange(len(z)) == len(z)-1) == bool(x)
        loss = np.where(own[:,None],high[:,None]-observed,observed-low[:,None])
        assert loss.min(initial=0)>=0
        # In every column of this difference, hide ranks [r,r+h) for both
        # wins, using every other record including the suffix for both.
        ps = np.zeros((len(z),len(t)+1),dtype=np.int64)
        np.cumsum(loss,axis=1,out=ps[:,1:])
        starts = len(t)+1-h
        guaranteed = leads[:,None]-(ps[:,h:]-ps[:,:starts])
        early = guaranteed[:-1].max(axis=0)
        final = guaranteed[-1]
        worst = np.minimum(early,final)
        k = int(worst.argmax())
        p = int(guaranteed[:-1,k].argmax())
        candidate = (int(worst[k]),x,k,int(z[p]),int(z[p]-cut[p]),int(early[k]),int(final[k]))
        if block is None or candidate[0] > block[0]:
            block = candidate
        # Separately reproduce the Tails prefix condition (Theorem 8):
        # for the win of x, hide the *entire* suffix from r onward.
        own_win = (leads[own,None]-ps[own,-1:]+ps[own,:starts]).max(axis=0)
        opponent = early if x else final
        value = int(np.minimum(own_win,opponent).max())
        prefix = value if prefix is None else max(prefix,value)
    assert prefix is not None and prefix <= block[0]
    return prefix,block


def direct_lead(v, hidden, p, left):
    """Replay the adverse-score assignments directly at p and H."""
    flags = np.zeros(v.shape, dtype=bool)
    flags.ravel()[hidden] = True
    def score(winner, z, cut):
        adverse = np.where(np.arange(2) == winner, H, C+1)
        filled = np.where(flags, adverse, v)
        total = np.where(filled <= cut, filled, 2*z).sum(axis=0)
        return int(total[1-winner]-total[winner])
    return score(0, p, p-left), score(1, H, H)


def replay_block(v, block, h):
    _, side, start, p, left, early, final = block
    runs = sorted((int(t), 2*r+side) for r,t in enumerate(v[:,side]) if C<t<=H)
    hidden = [idx for _,idx in runs[start:start+h]]
    assert len(hidden)==h
    assert direct_lead(v, hidden, p, left) == (early, final)


def verify_exact(cases):
    """Optional integer check of the cap and the next tick, independent of quotas."""
    import os
    import subprocess
    import sys
    import tempfile
    sys.path.insert(0, str(ROOT/'par2'))
    import par2_exact as search
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp)/'budget.so'
        subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-shared','-fPIC',
                        str(ROOT/'par2'/'par2_search.cpp'),'-o',str(lib)],check=True)
        search.init(lib)
        inputs={y:load(y) for y in (2025,2026)}
        for r in cases:
            y,a,b = r['year'],r['A'],r['B']
            _,names,w = inputs[y]
            v = w[:,[a,b]]
            _,_,_,ix,(x,sites,_),(last,loc,_) = search.prepare(
                (y,a,b,names[a],names[b],1,60,v))
            final = last[np.all(loc==(H,0),axis=1)]
            assert len(final)==1
            h = r['h']
            # The original search uses the minimum integer demand ONE+1.
            # Both tests have demand >= ONE+1, so retained early sites suffice.
            for offset in (0,1):
                demand = r['exact']+offset
                delta = demand-(ONE+1)
                assert delta>=0
                keep = x[:,0]>=delta
                if not keep.any() or final[0,0]<delta:
                    assert offset==1
                    continue
                X,Y = x[keep].copy(),final.copy()
                X[:,0] -= delta
                Y[:,0] -= delta
                # Search only for a hidden set of size >= h.
                n,hidden,meta = search.solve(X,Y,h-1)
                if offset:
                    assert n==h-1 and hidden is None
                else:
                    assert n>=h and hidden is not None
                    p,left=map(int,sites[keep][meta[0]])
                    assert min(direct_lead(v,ix[hidden[:h]],p,left)) == demand
    print('PASS independent integer search at all exact caps and one tick above')


def study():
    reference={key(r):r for r in rows('anchor_reference.csv')
               if not (r['public_early'] or r['public_final'])}
    caps={(*key(r),r['h']):r for r in rows('anchor_caps.csv')}
    cases=[]
    for year in (2025,2026):
        _,names,w = load(year)
        for pair,r in sorted(reference.items()):
            if pair[0] != year:
                continue
            v = w[:,[r['A'],r['B']]]
            assert v.shape==(400,2)
            m = int(((v>C)&(v<=H)).sum())
            assert m == r['m']
            K = r['tails']
            h = m-K
            c = caps[(*pair,h)]
            t,block = block_caps(v,h)
            replay_block(v,block,h)
            b,side,start,p,left,early,final=block
            assert max(c['F'],t) == c['tails']
            assert t <= b <= c['exact'] <= c['R']
            assert c['F'] <= ONE < c['exact']
            assert ONE < t
            if h==0:
                assert c['R']==c['exact']==t==b
            cases.append(dict(year=year,i=pair[1],j=pair[2],A=r['A'],B=r['B'],
                m=m,K=K,h=h,budget_optimal=int(K==r['exact']),F=c['F'],R=c['R'],
                prefix=t,block=b,basic=c['basic'],path=c['path'],exact=c['exact'],
                gain=c['exact']-b,solver=(r['A'],r['B'])[side],first_rank=start+1,
                early_event=p,left=left,early_lead=early,final_lead=final))
    # Do not assume a strict gain when a change of list only ties the block.
    assert len(cases)==60
    shortest=[r for r in cases if r["budget_optimal"]]
    assert len(shortest)==52
    assert sum(r["exact"] > r["block"] for r in cases)==15
    assert sum(r["exact"] > r["block"] for r in shortest)==9
    assert sum(r["path"] > r["block"] for r in shortest)==9
    assert sum(r["basic"] > r["block"] for r in shortest)==9
    assert sum(r["path"] > r["basic"] for r in shortest if r["exact"] > r["block"])==7
    assert all(r["path"] <= r["exact"] for r in cases)
    focal, = [r for r in cases if key(r)==(2026,6,14)]
    assert tuple(focal[k] for k in ("K","h","block","basic","path","exact")) == (
        274,42,471080000,772650042,807620000,811260000)
    # Determine the cost of preserving H relative to the true Free minimum.
    cost_ties=[r for r in reference.values() if r["exact"]==r["free"]]
    assert len(cost_ties)==12
    assert sorted((key(r),r["exact"],r["tails"]) for r in cost_ties
                  if r["tails"]>r["free"])==[((2025,9,17),196,201),((2025,10,18),307,308)]
    return cases


def report(cases):
    def ticks(n):
        return Decimal(n)/ONE
    for label,subset in [('2025',[r for r in cases if r['year']==2025]),
                         ('2026',[r for r in cases if r['year']==2026]),('All',cases),
                         ('K optimal',[r for r in cases if r['budget_optimal']])]:
        mean=lambda key: ticks(sum(r[key] for r in subset))/len(subset)
        print(label,len(subset),'pairs, full disclosures',sum(r['h']==0 for r in subset))
        print('  Block certifies 1 s',sum(r['block']>ONE for r in subset),
              'Basic optimum',sum(r['basic']==r['exact'] for r in subset),
              'Path optimum',sum(r['path']==r['exact'] for r in subset))
        print('  Better than block',sum(r['gain']>0 for r in subset),
              'block beats prefix',sum(r['block']>r['prefix'] for r in subset),
              'no positive block margin',sum(r['block']<=0 for r in subset))
        print('  Mean margins or signed leads (s):',
              ' '.join(f'{k}={mean(k):.9f}' for k in ['prefix','block','basic','path','exact','gain']))
    for r in sorted(cases,key=lambda r:-r['gain']):
        if r['gain']>0 or r['block']!=r['prefix'] or r['h']==0:
            print(key(r),'K',r['K'],'h',r['h'],'prefix, block, basic, path, exact, gain (s)',
                  ' '.join(str(ticks(r[k])) for k in ['prefix','block','basic','path','exact','gain']))


def main():
    if not __debug__:
        raise SystemExit('Use Python with assertions enabled.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--verify',action='store_true',help='independent C++17 exact search')
    args=parser.parse_args()
    cases=study()
    if args.verify:
        verify_exact(cases)
    report(cases)
    if args.csv:
        with args.csv.open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=cases[0],lineterminator='\n')
            writer.writeheader()
            writer.writerows(cases)


if __name__=='__main__':
    main()
