"""Test minimising total loss before balancing the two leads (Theorem 11).

Run python -B experiments/min_total.py in the study root. The reference
tables for each protocol are opened only after its entire scan. Optional
--csv writes one row per (protocol, year, pair, omission count) above the
count floor, including the restricted and unrestricted margin ceilings.
"""
from pathlib import Path
import argparse
from tempfile import TemporaryDirectory
from collections import defaultdict
import csv
import fold
from exchange_layers import bitsets,run
from profiles import S, H, cases
from after_split import inputs
from path_summary import selected


# Keep all ties for least total loss in each cell. In E, positive-y B
# raises x+y above Dp and therefore must be chosen only if forced.
# In R, A with y<Dq is strictly cheaper than B. Include these A first,
# then allow ties with the other A. The existing bound tc[r] remains
# valid: if it binds, its A-for-B exchange also preserves minimum total.
def check_small():
    """Enumerate hidden subsets directly, retaining every minimum-total tie."""
    from itertools import combinations
    from check_two import _sites, _all_sums, _examples, _losses
    profiles=rows=unequal=0
    for cols,ell,horizon,F,fixed in _examples():
        sites=[s for s in _sites(cols,ell,horizon,fixed) if s[2]>F]
        if len({s[3] for s in sites})<2:
            continue
        late=[(s,t) for s,col in enumerate(cols) for t in col if ell<=t<=horizon]
        loss={s:_all_sums(_losses(late,s,ell,horizon)) for s in sites}
        m=len(late)
        expected=[F]*(m+1)
        full=[F]*(m+1)
        for a,b in combinations(sites,2):
            if a[3]==b[3]:
                continue
            E=sum(1<<k for k,(s,t) in enumerate(late)
                  if (t<=a[0]-a[1])==(s==a[3]))
            cells={}
            for mask in range(1<<m):
                h,e=mask.bit_count(),(mask&E).bit_count()
                x,y=loss[a][mask],loss[b][mask]
                v=min(a[2]-x,b[2]-y)
                full[h]=max(full[h],v)
                item=(-(x+y),v)
                cells[h,e]=max(cells.get((h,e),item),item)
            for (h,e),(_,v) in cells.items():
                expected[h]=max(expected[h],v)
        table,branches,_=fold.scan_pair(cols,sites,ell,horizon,F,2)
        got=[v[0] for v in fold.complete(table,branches)]
        assert got==expected
        profiles+=1
        rows+=len(got)
        unequal+=sum(x<y for x,y in zip(got,full))
    print('PASS direct enumeration',profiles,'small logs,',rows,
          'omission counts,',unequal,'strict losses',flush=True)


def solve(mode):
    answer={}
    for key,_,cols in cases([2025,2026]):
        data,sites,floor,top=inputs(mode,cols)
        if top<=floor:
            continue
        table,branches,_=fold.scan_pair(data,sites,fold.ELL,H,floor,2)
        for h,row in enumerate(table):
            result=run((row[2],row[1],branches.get(h,[])),bitsets)
            if row[0]>floor:
                v=result[0]
                assert floor<=v<=row[1]<=row[0]
                answer[key,h]=v
    return answer


def evaluate(mode,answer):
    name='anchor_caps' if mode=='Horizon' else 'caps'
    ref={(key,r['h']):r for key,r in selected('results/'+name)}
    assert answer.keys()==ref.keys()
    changed={}
    thresholds=defaultdict(list)
    data=[]
    for (key,h),val in sorted(answer.items()):
        row=ref[key,h]
        assert row['F']<=val<=row['exact']
        difference=row['exact']-val
        if difference:
            changed[key,h]=difference
        thresholds[key].append((h,row['exact'],val))
        data.append((mode,*key,h,row['F'],val,row['exact'],difference))
    summ=400*S
    counts=[]
    for key,items in thresholds.items():
        if ref[key,0]['F']<=summ<ref[key,0]['exact']:
            unrestricted=max(h for h,z,v in items if z>summ)
            restricted=max(h for h,z,v in items if v>summ)
            assert restricted<=unrestricted
            counts.append((key,unrestricted-restricted))
    print(mode, len(answer),'thresholds on',len(thresholds),'pairs,',
          len(changed),'strict losses on',len({k for k,h in changed}),'pairs')
    print('1 s joint',len(counts),'pairs,',sum(d>0 for key,d in counts),
          'larger minima,',sum(d for key,d in counts),'additional records')
    if changed:
        key,h=max(changed,key=changed.get)
        print('max loss', key, 'h',h,'from',ref[key,h]['exact']/summ,
              'to',answer[key,h]/summ,'mean seconds, gap',changed[key,h]/summ)
    print('PASS',mode,'all restricted ceilings within original bounds',flush=True)
    return data


def main():
    if not __debug__:
        raise SystemExit('Enable assertions.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path)
    args=parser.parse_args()
    data=[]
    with TemporaryDirectory() as temp:
        fold.build(temp)
        check_small()
        for mode in ('Horizon','Free'):
            data.extend(evaluate(mode,solve(mode)))
    if args.csv:
        with args.csv.open('w',newline='') as f:
            out=csv.writer(f,lineterminator='\n')
            out.writerow('mode year i j h F minimum_total exact gap'.split())
            out.writerows(data)


if __name__=='__main__':
    main()
