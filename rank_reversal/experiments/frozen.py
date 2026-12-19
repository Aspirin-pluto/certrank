"""Apply the previously fixed four-group rule with 60s checkpoint, 1s mean margin."""
from profiles import *
import window_round as wr
import intervals
from concurrent.futures import ProcessPoolExecutor
import argparse,json

def test(z):
    key,names,cols=z
    t=np.array(cols,dtype=np.int64).T.copy()
    n=len(cols[0])
    wr.E=n*S
    d=wr.m.budget_points(t)
    gaps=np.hstack([wr.m.score_curves(t,d,'par2'),wr.m.score_curves(t,d[1:],'par2','left')])
    gap=gaps[1]-gaps[0]
    if min(gap)>=-wr.E or max(gap)<=wr.E:return
    case=(*key,t)
    res=intervals.classify(case)
    if not res:return
    r,triples,blocks=res
    if r['stage'] in ('middle','extreme','spacing'):
        entry=intervals.construct(case,r,triples[r['selected']])
        entry['den']=801
        assert (801>=2*n+1)
    else:entry=dict(year=key[0],i=key[1],j=key[2],stage=r['stage'])
    return (r,triples,blocks,entry)
def run(workers):
    with ProcessPoolExecutor(workers) as pool:
        answers=[z for z in pool.map(test,cases([2025,2026,20260])) if z]
    for name,rows in [('pairs',[z[0] for z in answers]),('triples',[t for z in answers for t in z[1]]),('blocks',[t for z in answers for t in z[2]])]:
        if rows:intervals.write(ROOT/'results'/('frozen_'+name+'.csv'),rows)
    with (ROOT/'results/frozen_witnesses.jsonl').open('w') as f:
        for z in answers:print(json.dumps(z[3],separators=(',',':')),file=f)
    for year in (2025,2026,20260):
        a=[z[0] for z in answers if z[0]['year']==year]
        print(year,len(a),Counter(r['stage'] for r in a),sum(r['bound'] for r in a),sum(r['width_any'] for r in a))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--workers',type=int,default=3)
    run(p.parse_args().workers)
