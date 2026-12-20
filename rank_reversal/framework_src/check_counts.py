"""Check the Fixed panel against the F5 tables at identical disclosure costs.
Pass the F5 rank_reversal/audit path to use the full CSV files, or use the
72-task extracts in evidence/ included with the drawing."""
import csv, json, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError('Enable assertions for verification.')
source = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'evidence'

def read(file, valid):
    with (source/(file+'.csv')).open(encoding='utf8',newline='') as f:
        out = {}
        for row in csv.DictReader(f):
            key = tuple(map(int, (row[x] for x in ('year','i','j','p'))))
            if key[0] in (2025,2026) and valid(key,row):
                assert key not in out
                out[key] = row
    return out

D = read('direct_fixed',lambda k,r:True)
F = read('three_blocks',lambda k,r:int(r['margin'])==1)
Z = read('fragmentation',lambda k,r:int(r['k'])==int(D[k]['exact1']))
assert D.keys()==F.keys()==Z.keys() and len(D)==72
assert len({x[:3] for x in D})==49
assert set(k[3] for k in D)=={1000,2500}
counts=Counter()
peaks=Counter()
for key,row in D.items():
    f,z=F[key],Z[key]
    n,m,K=int(row['n']),int(row['m']),int(row['exact1'])
    assert K==int(f['exact'])==int(z['k'])
    assert n==400 and int(f['m'])==m==K+int(z['h'])
    assert int(z['exact'])>=min(int(f['lead_p_us']),int(f['lead_q_us']))>10**6*n
    c,g=int(f['min_blocks']),int(z['segments'])
    assert 0<c<=g and c==int(f['A_blocks'])+int(f['B_blocks'])
    assert g==int(z['A_count'])+int(z['B_count'])
    counts[c]+=1
    peaks[g]+=1
spec=json.loads((ROOT/'flow.json').read_text())['fixed']
assert len(D)==spec['tasks']
assert [counts[i] for i in range(1,6)]==spec['oneSecondByMinBlocks']
assert [peaks[i] for i in range(1,6)]==spec['atCeilingByMinBlocks']
print('PASS. 72 Fixed tasks, 49 solver pairs. K is the same within each task.')
print('At most two hidden blocks suffice for the one-second margin:',counts[1]+counts[2])
print('At least four are necessary at the exact ceiling:',sum(freq for i,freq in peaks.items() if i>=4))
