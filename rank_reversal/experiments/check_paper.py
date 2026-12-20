"""Derive the two Fixed tables and key aggregate claims. No solver or third-party imports."""
import argparse
from decimal import Decimal,ROUND_HALF_UP
from pathlib import Path
import sys, csv, re, json
from statistics import median

from five import raw
from tails import tails

ROOT=Path(__file__).resolve().parents[1]
PAPER=ROOT.parent/'sat2027'
def read(file):
    with (ROOT/'audit'/f'{file}.csv').open() as f:
        for r in csv.DictReader(f):
            yield {k:int(v) if k!='hidden_ids' and v.lstrip('-').isdigit() else v for k,v in r.items()}
def task(r):return tuple(r[k] for k in ('year','i','j','p'))
def index(name,extra=()):
    out={}
    for r in read(name):
        k=task(r)+tuple(r[v] for v in extra)
        assert k not in out
        out[k]=r
    return out

def tails_matches(d, late):
    """Replay Tails on both solvers at the two prescribed deadlines."""
    columns = raw(ROOT)
    unit = 10**6
    checkpoint, horizon = 60*unit, 5000*unit
    matches = 0
    for key in late:
        row = d[key]
        a, b = (columns[row['year']][row[s]] for s in ('A', 'B'))
        p = row['p']*unit
        def score(col):
            return sum(t if t <= p else 2*p for t in col)
        gp, gq = score(b)-score(a), sum(a)-sum(b)
        assert (gp, gq) == (row['lead_p_us'], row['lead_q_us'])
        curve = {(p, False): gp, (horizon, False): -gq}
        runs = [sorted((t, 2*i+s) for i,t in enumerate(col) if checkpoint < t <= horizon)
                for s,col in enumerate((a,b))]
        assert sum(map(len, runs)) == row['m']
        h = max(len(tails(s, curve, runs[s], checkpoint, horizon, row['n']*unit)[0])
                for s in (0,1))
        assert row['m'] - h >= row['exact1']
        matches += row['m'] - h == row['exact1']
    return matches


def main():
    if not __debug__:sys.exit('Enable Python assertions.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recomputed', action='store_true',
                        help='check regenerated results without the original CPU measurements')
    args = parser.parse_args()
    article=(PAPER/'main.tex').read_text()
    numbers=re.sub(r'\s+','',article)
    d=index('direct_fixed')
    curves=index('record_curve',['h'])
    flex=index('flexible',['h'])
    seg=index('fragmentation',['h'])
    three=index('three_loss',['h'])
    alt=index('cent')
    tol=index('tolerance')
    stability=index('stability')
    B=index('three_blocks',['margin'])
    assert len(curves)==len(flex)==16106 and curves.keys()==flex.keys()
    assert len(three)==len(seg)==1768 and three.keys()==seg.keys()
    assert len(d)==601 and len(B)==1178
    out={}
    for k,v in d.items():
        h=v['m']-v['exact1']
        r=curves[k+(h,)]
        assert r['k']==v['exact1'] and r['exact']>400000000
        out[k]={**r,**flex[k+(h,)]}
    early={k:r for k,r in out.items() if k[0]<2025}
    late={k:r for k,r in out.items() if k[0]>=2025}
    for g,res in [(early,(529,390,212052,225236)),(late,(72,49,24833,26529))]:
        assert (len(g),len({k[:3] for k in g}),sum(r['k'] for r in g.values()),sum(r['m'] for r in g.values()))==res
    for name,metric in zip(['Split','Two','Swap','Window','Path','Exact'],['blocks','two','local','window','path','exact']):
        tests=[sum(r[metric]>400000000*m for r in g.values()) for g in [early,late] for m in [1,2]]
        losses=[r['exact']-r[metric] for r in late.values()]
        assert min(losses)>=0
        last=str((Decimal(max(losses))/400000000).quantize(Decimal('.00001'),rounding=ROUND_HALF_UP)) if max(losses) else '0'
        row='&'.join(map(str,[name,*tests,losses.count(0),last]))
        assert row+'\\\\' in numbers,row
        print('Table 1',row)
    assert late.keys()==alt.keys()==tol.keys()==stability.keys()
    assert all(r['overlap_excludes']==1 for r in stability.values())
    assert sum(r['delta']>0 for r in alt.values())==56
    assert sum(r['segments']!=r['old_segments'] for r in alt.values())==11
    assert sum(d[k]['blocks1']-r['k'] for k,r in late.items())==48
    assert sum(B[k+(2,)]['min_blocks']<=2 for k in late if d[k]['exact2']!=-1)==sum(d[k]['exact2']!=-1 for k in late)==70
    assert tails_matches(d, late) == 25
    print('Tails matches 25 of 72 minima at the one-second margin.')
    assert all(r['blocks']<=3 and r['achieved']>=r['target']>400000000 for r in tol.values())
    for k,r in seg.items():
        v=three[k]
        assert v['exact']==r['exact']==curves[k]['exact'] and r['k']==curves[k]['k']
        assert (r['segments']<=3)==(v['three']==v['exact'])
        assert (r['segments']<=2)==(flex[k]['two']==v['exact'])
        assert v['loss']==v['exact']-v['three']>=0
        assert v['is_minimum']==(r['k']==late[k[:4]]['k'])
        if v['is_minimum']:
            assert (r['segments'],r['exact'])==(alt[k[:4]]['old_segments'],alt[k[:4]]['old_ceiling'])
    for s,z in [('60.000001',[B[k+(1,)]['min_blocks'] for k in late]),('60.000001',[v['old_segments'] for v in alt.values()]),('60.01',[v['segments'] for v in alt.values()])]:
        row=s+''.join('&'+str(z.count(c)) for c in range(1,6))
        assert min(z)>=1 and max(z)<=5 and row+'\\\\' in numbers
        print('Table 2',row)
    assert (max(v['loss'] for v in three.values() if v['is_minimum']),max(v['loss'] for v in three.values()))==(250012,1620000)
    assert [sum(v['segments']>=j for v in seg.values()) for j in (4,5)]==[249,25]
    assert len({k[:3] for k,v in alt.items() if v['old_segments']>=4})==23
    if not args.recomputed:
        logs=index('measure_fixed',['trial'])
        assert len(logs)==360 and all(r['path_matches_min']==1 and r['h']==r['upper_h']==late[task(r)]['h'] for r in logs.values())
        def medians(fields):
            return [median([sum(logs[k+(t,)][name] for name in fields) for t in range(1,6)])/1e6 for k in late]
        a=medians(['exact_curve_ns']);b=medians(['two_ns','swap_incr_ns'])
        measured = [round(v, 2) for v in (median(a), max(a), median(b))]
        assert measured == [4.01, 51.53, 1.65], (
            f'Archived CPU sample mismatch: {measured} ms. '
            'Keep new timings in build/benchmark/measure_fixed.csv.'
        )
        print('PASS original CPU timing sample.')
    trace=json.loads((ROOT/'audit/trace291.json').read_text())['records']
    x=late[(2026,6,12,2500)]
    assert [min(r['us']) for r in trace]==[x[f] for f in ('blocks','two','local','path','exact')]
    assert trace[-1]['ranks']==[[2,3,12,87,*range(133,152)],[121]]
    assert alt[(2026,6,12,2500)]['ceiling']==1391010000
    assert sum(v['path']>400000000 for v in late.values())==72
    print('PASS Fixed cohorts, precision endpoints, Figure 1 and block losses.')
if __name__=='__main__':main()
