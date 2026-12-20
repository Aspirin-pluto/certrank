"""Reproduce the 274-record example directly from the 2026 log.

Only Python's standard library is needed. No optimisation outputs are inputs.
Run from rank_reversal/ with: python -B experiments/check_equal_length.py
Pass --export to regenerate the two lists and their public checkpoint.
"""
from pathlib import Path
from decimal import Decimal
from itertools import accumulate, combinations
from collections import defaultdict
import argparse, csv, json

ROOT = Path(__file__).resolve().parents[1]
S = 10**6
A, C, H = 30*S, 60*S, 5000*S
L = C+1
ONE = 400*S
P = 1305450000

def columns():
    logs = defaultdict(dict)
    with (ROOT/'data/raw/sc2026/scores.csv').open(newline='') as stream:
        for r in csv.DictReader(stream):
            if not r['solverid'].endswith('[main]'):
                continue
            value = Decimal(r['score'])*S
            assert int(value)==value
            if r['status'] in ('sat-verified', 'unsat-verified'):
                assert value==Decimal(r['runtime'])*S and value <= H
            else:
                assert value==2*H
            d = logs[r['solverid']]
            assert r['instanceid'] not in d
            d[r['instanceid']] = int(value)
    solvers = [sorted(logs)[k] for k in (6,14)]
    assert solvers==['guo_kissat-ae-hucb[main]','yalun_kissat-eda-3[main]']
    keys = sorted(logs[solvers[0]])
    assert len(keys)==400 and keys==sorted(logs[solvers[1]])
    return solvers,keys,[[logs[s][k] for k in keys] for s in solvers]

def cost(t,z,left=0):
    return t if t<=z-left else 2*z

def totals(cols):
    knots = {A,L,H}|{v for col in cols for v in col if A<=v<=H}
    def lead(z,left):
        return sum(cost(y,z,left)-cost(x,z,left) for x,y in zip(*cols))
    # For tests at or above one second, a full-log early lead of at
    # most one second per instance cannot qualify after masking either.
    early = [(z,l,lead(z,l)) for z in sorted(knots) for l in (1,0)
             if A<=z-l<H and lead(z,l)>ONE]
    assert len(early)==12
    return early,-lead(H,0)

def sums(seq):
    return list(accumulate(seq,initial=0))

def candidates(late,early,final,h,threshold):
    """Enumerate every site and split whose optimistic lead beats threshold."""
    for z,left,x in early:
        assert z-left>=L
        a,b = [[v for v,_ in col if v<=z-left] for col in late]
        aa,bb = [[v for v,_ in col if v>z-left] for col in late]
        va = sums(2*z-v for v in reversed(a))
        vb = sums(v-L for v in b)
        ua = sums(v-L for v in aa)
        ub = sums(H-v for v in reversed(bb))
        for i in range(min(len(a),h)+1):
            for j in range(min(len(b),h-i)+1):
                for beta in range(max(0,h-i-j-len(aa)),min(h-i-j,len(bb))+1):
                    alpha = h-i-j-beta
                    f = x-beta*(2*z-L)
                    g = final-i*(2*z-L)-j*(H-L)-ua[alpha]-ub[beta]
                    M = va[i]+vb[j]
                    N = va[-1]-va[len(a)-i]+vb[-1]-vb[len(b)-j]
                    if min(f-M, g+N, (f+g)//2)>threshold:
                        yield z,left,(i,j,alpha,beta),f,g

def replay(cols,hidden,z,left=0):
    """Directly fill unobserved values against each winner at its own time."""
    def gap(w,t,l):
        def score(k):
            bad = H if k==w else L
            return sum(cost(bad if (k,r) in hidden else v,t,l) for r,v in enumerate(cols[k]))
        return score(1-w)-score(w)
    return gap(0,z,left),gap(1,H,0)

def block_ceiling(cols,late,early,h):
    best = -1
    for k,col in enumerate(late):
        for start in range(len(col)-h+1):
            hidden = {(k,r) for _,r in col[start:start+h]}
            for z,left,_ in early:
                best = max(best,min(replay(cols,hidden,z,left)))
    return best

def seconds(t):
    return str(Decimal(t)/S)

def release(names,keys,cols,late,hidden):
    # Use an ordinary point one microsecond before the event. The limiting
    # value itself is not claimed as a strict win.
    z = P-1
    leads = replay(cols,hidden,z)
    assert len(hidden)==42 and min(leads)>2*ONE
    public = {name:{key:'timeout' if t>H else ('late' if t>C else t)
                    for key,t in zip(keys,col)} for name,col in zip(names,cols)}
    records = {name:{keys[r]:v for v,r in late[k] if (k,r) not in hidden}
               for k,name in enumerate(names)}
    assert sum(map(len,records.values()))==274
    return public,dict(early_us=z,final_us=H,margin_us=2*S,
                       early_winner=names[0],final_winner=names[1],
                       disclosures_us=records,guaranteed_totals_us=list(leads))

def run(export):
    names,keys,cols = columns()
    late = [sorted((v,r) for r,v in enumerate(col) if C<v<=H) for col in cols]
    assert list(map(len,late))==[154,162]
    early,final = totals(cols)
    assert not list(candidates(late,early,final,43,ONE))
    best_block = block_ceiling(cols,late,early,42)
    assert best_block==471080000
    # Subsets of two among the 112 earlier solves, plus the 40
    # least expensive unfinished solves of the same configuration.
    before,after = late[0][:112],late[0][112:]
    assert before[-1][0]<P<=after[0][0]
    common = {(0,r) for v,r in after[:40]}
    def omissions(pair):
        return common|{(0,before[i][1]) for i in pair}
    def value(pair):
        return min(replay(cols,omissions(pair),P,1))
    # The first-loss order is decreasing runtime. First move the
    # rightmost chosen index, then the leftmost one.
    path = [(j,111) for j in range(110,-1,-1)]+[(0,j) for j in range(110,0,-1)]
    path_best,path_pair = max((value(pair),pair) for pair in path)
    assert path_best==807620000
    only, = candidates(late,early,final,42,path_best)
    z,left,split,f,g = only
    assert (z,left,split)==(P,1,(2,0,40,0))
    def exact(pair):
        W = sum(2*P-before[r][0] for r in pair)
        return min(f-W,g+W)
    choices = [(exact(pair),pair) for pair in combinations(range(112),2)]
    ceiling, pair = max(choices)
    assert len(choices)==6216 and ceiling==value(pair)==811260000
    assert pair==(62,106) and pair not in path
    # A concrete finite budget suffices with 275 records at the boundary.
    hidden_41=max((common|{(0,r)} for _,r in before),
                  key=lambda mask:min(replay(cols,mask,P-1)))
    assert len(hidden_41)==41 and min(replay(cols,hidden_41,P-1))>ceiling
    print('PASS 273 impossible at 1 s, 274 sufficient at 2 s, 275 necessary and sufficient at 2.02815 s')
    print('Mean ceilings (s), block / path / exact:',*(Decimal(t)/ONE for t in (best_block,path_best,ceiling)))
    print('One split remains above the path ceiling:',split,'at',seconds(z),'s (left limit).')
    print('Checked',len(choices),'pairs. Winning ranks in increasing time order:',pair[0]+1,pair[1]+1)
    for method,selection in [('path',path_pair),('exact',pair)]:
        checkpoint,cert = release(names,keys,cols,late,omissions(selection))
        for name,obj in [('public',checkpoint),(method,cert)]:
            file = ROOT/'examples'/('Horizon_6_14_'+name+'.json')
            encoded = (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()
            if export:
                file.write_bytes(encoded)
            else:
                assert file.read_bytes()==encoded

if __name__=='__main__':
    if not __debug__: raise SystemExit('Enable assertions.')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--export',action='store_true')
    run(p.parse_args().export)
