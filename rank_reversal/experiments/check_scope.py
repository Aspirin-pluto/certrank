"""Cross-check two section 6 claims across all tasks, without floating-point rounding."""
from pathlib import Path
from collections import Counter
import csv
root=Path(__file__).resolve().parents[1]
if not __debug__:
    raise RuntimeError('Leave assertions enabled.')
def read(folder, name):
    with (root/folder/(name+'.csv')).open(encoding='utf-8',newline='') as f:
        for row in csv.DictReader(f):
            yield {k:int(v) if v.lstrip('-').isdigit() else v for k,v in row.items()}
def task(r):
    return (r['year'],r['i'],r['j'],r['p'])
k=(2025,10,17,2500)
row=next(r for r in read('audit','record_curve') if task(r)==k and r['k']==345)
swap=next(r for r in read('audit','flexible') if task(r)==k and r['h']==row['h'])
assert row['n']==400 and (swap['local'],row['path'],row['exact'])==(398590017,400030008,400220012)
assert (row['path']-400000000)*100==7502*400
D={task(r):r for r in read('audit','direct_fixed') if r['year']>=2025}
B={task(r):r['min_blocks'] for r in read('audit','three_blocks') if r['margin']==1 and task(r) in D}
C={task(r):r['segments'] for r in read('audit','fragmentation') if r['k']==D[task(r)]['exact1']}
assert D.keys()==B.keys()==C.keys()
assert Counter((B[t]<=2,C[t]>=4) for t in D)=={(True,True):27,(False,True):2,(True,False):43}
layers=list(read('results','exchange_layers'))
assert len(set((r['mode'],r['year'],r['i'],r['j'],r['h']) for r in layers))==len(layers)
assert all(r['path']<r['overlap'] and r['path']<=r['result']<=r['overlap'] for r in layers)
assert Counter(r['mode'] for r in layers)=={'Horizon':761,'Free':843}
cut=400000000
for name,total,differences in [('min_total_dev',586,{(2021,15,18),(2021,15,21),(2022,18,32)}),('min_total',60,set())]:
    best={}
    for r in read('results',name):
        if r['mode']!='Horizon' or r['F']>cut or r['exact']<=cut:continue
        key=(r['year'],r['i'],r['j'])
        ans=best.setdefault(key,[-1,-1])
        for i,col in enumerate(('exact','minimum_total')):
            if r[col]>cut:
                ans[i]=max(ans[i],r['h'])
    assert len(best)==total
    assert all(0<=b<=a<=b+1 for a,b in best.values())
    assert set(k for k,(a,b) in best.items() if a!=b)==differences
    print(name, len(best),len(differences))
print("PASS  Task intersection 27, Path v. Swap, 761 + 843 open thresholds, and losses 3/586 and 0/60 at one second.")
