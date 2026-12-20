"""Prove stability of the one-second minimum for an interval of public lower endpoints."""
import csv
from pathlib import Path
import sys
from five import ROOT, claims, inputs, raw, splits
from collections import Counter
from fractions import Fraction as Q
root = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
rows = claims(root)
times = raw(root)

def key(r): return tuple(int(r[s]) for s in ('year','i','j','p'))
cent={key(r):r for r in csv.DictReader((root/'audit/cent.csv').open())}
assert len(cent)==len(rows)==72
def tick_test():
    H=6
    a,b=(3,None),(5,6)
    p=Q(13,4)
    def score(w,t):return sum(x if x is not None and x<=t else 2*t for x in w)
    first=score(b,p)-score(a,p);last=score(a,H)-score(b,H)
    demand=Q(16,5)
    assert (first,last)==(Q(7,2),4) and min(first,last)>demand
    assert min(first,last)<int(demand)+1
    assert 4*min(first,last)>=int(4*demand)+1
    print('PASS off-grid counterexample and corrected rational comparison.')
tick_test()
out=[];d=9999
for r in rows:
    g,f,p,h,z,seg,groups=inputs(r, times)
    c=cent[key(r)]
    assert int(c['old_ceiling'])==z and int(c['old_segments'])==seg
    assert min(t[4] for a in groups for t in a)>=60010000
    assert 0<=int(c['ceiling'])-z<=h*d
    # The old interval relaxation already rules out h+1 omissions after
    # granting both leads all of the largest possible improvement.
    threshold=400000001-(h+1)*d
    proof=not any(splits(g,f,p,h+1,threshold,groups))
    out.append(([ *key(r),h,threshold,int(proof)]))
with (root/'audit/stability.csv').open('w',newline='') as file:
    writer=csv.writer(file,lineterminator='\n')
    writer.writerow('year i j p h relaxed_threshold overlap_excludes'.split())
    writer.writerows(out)
print('Endpoints and all intermediate values, exclusions via overlap:',sum(a[-1] for a in out),'of',len(out))
print('Ceiling changes and block changes',sum(r['delta']!='0' for r in cent.values()),sum(r['segments']!=r['old_segments'] for r in cent.values()))
print('Centisecond block histogram',sorted(Counter(int(r['segments']) for r in cent.values()).items()))
