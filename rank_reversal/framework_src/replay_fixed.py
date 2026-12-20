"""Replay the 72 fixed-timeout tasks displayed in Figure 2.
python -B replay_fixed.py /path/to/F5/rank_reversal --out replay.csv
Uses the F5 profiles, three-block and fragmentation kernels; NumPy and C++17.
"""
import argparse,csv,sys,tempfile
from collections import Counter
from pathlib import Path
from itertools import combinations
import numpy as np

def replay(root):
    sys.path.insert(0,str(root/'experiments'))
    from profiles import load,S,H
    from three_blocks import raw, ELL, Side, solve,verify
    from fragmentation import kernel, solve as segments
    def table(name, include):
        selected = {}
        with (root/'audit'/name).open(newline='') as f:
            for row in csv.DictReader(f):
                k = tuple(int(row[field]) for field in ('year','i','j','p'))
                if k[0] in (2025, 2026) and include(k, row):
                    if k in selected:
                        raise ValueError(f"Duplicate task {k} in {name}")
                    selected[k] = row
        return selected
    direct = table('direct_fixed.csv', lambda k, r: True)
    low = table('three_blocks.csv', lambda k, r: r['margin'] == '1')
    high = table('fragmentation.csv', lambda k, r: r['k'] == direct[k]['exact1'])
    assert len(direct)==72 and direct.keys()==low.keys()==high.keys()
    # Reconstruct eligible tasks with the raw scores and adverse endpoint fills.
    allowed={}
    for y in [2025,2026]:
        _,names,columns=load(y)
        for early in [1000,2500]:
            p=early*S
            x,yend=[np.where(columns<=d,columns,2*d).sum(axis=0) for d in (p,H)]
            for i,j in combinations(range(len(names)),2):
                v=x[j]-x[i];w=yend[i]-yend[j]
                if (v<0)!=(w<0) or min(abs(v),abs(w))<=len(columns)*S:continue
                a,b=(i,j) if v>0 else (j,i)
                pair=columns[:,[a,b]].copy()
                late=np.flatnonzero((pair>=ELL)&(pair<=H))
                if max(raw(pair,p,late))>len(pair)*S:continue
                allowed[(y,i,j,early)]=(a,b,pair,len(late))
    assert allowed.keys()==direct.keys(), (len(allowed),len(direct),sorted(allowed.keys()-direct.keys())[:8],sorted(direct.keys()-allowed.keys())[:8])
    with tempfile.TemporaryDirectory() as tmp:
        fn=kernel(tmp)
        for task,(a,b,t,m) in sorted(allowed.items()):
            r=direct[task]
            assert (a,b,m)==tuple(int(r[k]) for k in ['A','B','m'])
            p=task[-1]*S
            K=int(r['exact1']); h=m-K
            first,last=raw(t,p,[])
            threshold=len(t)*S+1
            top=int(high[task]['exact'])
            assert int(low[task]['exact'])==K and int(high[task]['h'])==h and top>=threshold
            # Check each original witness in its own solve-time ordering.
            for d,nblocks,need in [(low[task],'min_blocks',threshold),(high[task],'segments',top)]:
                ids=list(map(int,d['hidden_ids'].split()))
                witness=verify(t,p,ids,h,need-1,int(d[nblocks]))
                if nblocks == 'min_blocks':
                    assert witness == [int(d[k]) for k in ('A_blocks','B_blocks','lead_p_us','lead_q_us')]
                else:
                    assert witness[:2] == [int(d['A_count']), int(d['B_count'])]
                    assert min(witness[2:]) == top
            def least(hidden,goal):
                # Set a nonbinding limit so infeasibility returns None.
                return segments(fn,t,p,first,last,hidden,goal,limit=hidden)
            assert least(h+1,threshold) is None,task
            assert least(h,top+1) is None,task
            answer=[]
            for z,expect in [(threshold,int(low[task]['min_blocks'])),(top,int(high[task]['segments']))]:
                blocks=least(h,z)
                assert blocks is not None and blocks[0]==expect,task
                room=np.array([first-z,last-z,first+last-2*z])
                ids,nblocks=solve(Side(t[:,0],0,p),Side(t[:,1],1,p),h,room)
                assert nblocks==(expect if expect<=3 else -1)
                if ids is not None: verify(t,p,ids,h,z-1,nblocks)
                answer.append(expect)
            yield dict(zip(['year','i','j','p','K','total_ceiling_us','blocks_1s','blocks_ceiling'],[*task,K,top,*answer]))

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Run without -O.')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('root',type=Path)
    arg.add_argument('--out',type=Path)
    a=arg.parse_args()
    rows=list(replay(a.root.resolve()))
    assert len(rows)==72
    print('72 fixed tasks,',len({(r['year'],r['i'],r['j']) for r in rows}),'solver pairs')
    for k in ('blocks_1s','blocks_ceiling'):
        print(k,sorted(Counter(r[k] for r in rows).items()))
    join=Counter((r['blocks_1s']<=2,r['blocks_ceiling']>=4) for r in rows)
    print('cross counts',join)
    assert join==Counter({(True,True):27,(True,False):43,(False,True):2})
    if a.out:
        with a.out.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print('PASS, both criteria; minimum costs, strict endpoints and block counts')
