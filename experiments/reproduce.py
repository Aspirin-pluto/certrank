"""Read-only checks of published claims. With --full, recompute all non-timing outputs."""
import argparse, hashlib, tempfile, subprocess, sys, json, math, platform
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
from audit import ROOT,read,tally,truth_pair,roots,S,H,certify_ticks
from summarize import summarize,select

def same(x,y):
    if isinstance(y,dict):
        return x.keys()==y.keys() and all(same(x[k],v) for k,v in y.items())
    if isinstance(y,(list,tuple)):
        return len(x)==len(y) and all(same(a,b) for a,b in zip(x,y))
    if isinstance(y,(float,int)):
        return math.isclose(float(x),y,abs_tol=1e-7,rel_tol=1e-12)
    return x==y
def main():
    if not __debug__:
        raise RuntimeError("Run without -O so that all experiment assertions are active")
    p=argparse.ArgumentParser()
    p.add_argument('--full',action='store_true')
    args=p.parse_args()
    print(sys.argv,platform.platform(),sys.version,np.__version__,datetime.now(timezone.utc),flush=True)
    shipped=ROOT/'results'
    results=[]
    def check(name,x,want=True):
        ok=same(x,want)
        results.append(ok)
        print('PASS' if ok else 'FAIL',name,('' if ok else f'got {str(x)[:120]} expected {str(want)[:120]}'))
    manifest=json.loads((ROOT/'data_sha256.json').read_text())
    check('input hashes',len(manifest)==196 and all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==h for k,h in manifest.items()))
    with tempfile.TemporaryDirectory() as td:
        out=Path(td) if args.full else shipped
        if args.full:
            subprocess.run([sys.executable,str(ROOT/'experiments/audit.py'),'--out',td],check=True)
            for f in sorted(out.glob('*.csv')):
                check('regenerated '+f.name,read(f)==read(shipped/f.name))
            check('regenerated audit.json',json.loads((out/'audit.json').read_text()),json.loads((shipped/'audit.json').read_text()))
        x=json.loads((out/'audit.json').read_text())
        d=summarize(out)
        check('regenerated summary from rows and recorded clocks',d,json.loads((shipped/'summary.json').read_text()))
        t,_=truth_pair(2023)
        for h,w in [(5000,165.420383835),(766.3,-32.248661165),(780,-32.162743665)]:
            check(f'D({h})',np.diff(np.minimum(t,round(h*S)),axis=1).mean()/S,w)
        check('full crossing',roots(t),[1557.40086663])
        check('subset crossing',roots(t[np.random.default_rng(0).choice(400,80,False)]),[1396.3068452])
        check('zero queries',certify_ticks(t,t,S,H),'R')
        raw=x['raw']
        check('all main pairs',len(read(out/'main_pairs.csv')),2177)
        check('opposite PAR-2 signs',[raw[str(y)][1] for y in (2022,2023,2024)],[41,35,10])
        c=read(out/'cross_pairs.csv')
        check('pairs',len(c),268)
        for k,expected in [('state',[229,0,1,38]),('at_H',[229,0,0,39]),('par_H',[220,0,0,48]),
                           ('rebase',[75,0,1,192]),('truncate',[14,0,1,253]),('no_lower',[3,0,0,265])]:
            check(k,tally(r[k] for r in c),expected)
        check('endpoint ambiguity by score',raw['unsupported'],dict(state=39,at_H=39,par_H=48))
        q=select(c,state='?')
        check('same hidden records',all(r['cloud']=='paracooba' and r['timeouts']=='179' for r in q))
        for k,w in [('best_A',[3,25.5,41]),('best_R',[139,154.5,177])]:
            z=[int(r[k]) for r in q]
            check(k,[min(z),np.median(z),max(z)],w)
        check('at most ten queries',sum(int(r['best_A'])<=10 for r in q),3)
        check('paired threshold sums', [int(r['best_R'])+int(r['best_A']) for r in q], [180]*38)
        check('smallest paired threshold gap',min(int(r['best_R'])-int(r['best_A']) for r in q),98)
        check('sensitivity',len(read(out/'sensitivity.csv')),6700)
        check('window change',raw['grid']['1/0'],[4,0,235,29])
        check('margin change',raw['grid']['30/0.5'],[228,0,0,40])
        check('sample-size results',[r[2] for r in raw['subsets']],[377,399,473])
        check('DP and subsets',x['oracle'],dict(kept=3000,tries=8719,hit=2656,coupled=1619,coupled_hit=1275,maxgap=3,slack=4,reductions=173))
        check('one free witness per scenario',all(min(int(r['kL']),int(r['kU']))==0 and r['lower']==r['upper'] for r in read(out/'primary.csv')))
        for y,k,num,bill,f in [('2022',18.05,36.10,361,39035),('2023',44.85,74.4,8814.5,52014.5),('2024',57.65,91.75,14125,55405)]:
            check(y+' oracle and policy',[d[y]['upper'],*d[y]['cheap'][:2],d[y]['full']],[k,num,bill,f])
            check(y+' count contrast spans zero',d[y]['diff'][0][1]<=0<=d[y]['diff'][0][2])
        check('tie sensitivity',d['2023']['hard_high'][2]<0<d['2023']['hard_high_restored'])
        v=d['elite']
        check('full panel',v['truth'],[84,8,56,32])
        check('no contradictions',all(r[s+'_state']==r['truth'] for r in read(out/'elite.csv') for s in ('cheap','rr','random')))
        check('active pairs',v['pairs'],40)
        for k,w in [('vs_rr',[3.55964314,8.16654214]),('vs_random',[19.66803158,41.43569955])]:
            check(k,[i[0] for i in v[k][:2]],w)
        for k,w in [('rr',1.98472443),('rr_bill',3.78947343),('rr_time',2.23966979)]:
            check('new draws '+k,v['batch'][k][0][0],w)
        for y,delta in [('2022',.45676888),('2024',1.71246062)]:
            check(y+' top-ten cap saving',d['other_years'][y]['_bill'][0],delta)
        check('witness budgets',[float(select(c,state='R')[0][k]) for k in ['h_maxL','h_minU']],[1796.92,30])
        check('separate bills at half budget',v['half_budget'],[980,850,160])
        check('deduplicated bills',v['shared_ci'][0],-.08453725)
        for row,t,w in zip(d['short'],[6.101,3.193,4.764,3.115,2.4374,2.50135,1.48855],
                              [6.180856,3.242056,4.022451,3.121327,2.430656,2.501951,1.487263]):
            check('T/c and wall/c at '+str(row[0]),[row[2],round(row[5],6)],[t,w])
        check('observed process outcomes',d['long'],[12,7,3,2])
        check('timeout at 30 s',d['long_tiers'][2],[30,7,4])
        from certrank.ticks import bands
        lo = np.array([[5,20],[25,40],[70,85]],dtype=np.int64)
        hi = np.array([[5,20],[100,40],[70,100]],dtype=np.int64)
        check('illustration before query',certify_ticks(lo,hi,20,100),'?')
        lo[1,0] = hi[1,0] = 85
        h, lower, upper = bands(lo, hi, 20, 100)
        check('illustration with one remaining interval',certify_ticks(lo,hi,20,100),'R')
        check('illustration witness margins',[lower[h==20].item()/3,upper[h==70].item()/3],[5,-5])
        recent = [r for r in read(out/'elite.csv') if int(r['seed'])>=4]
        check('decision curves at zero and full budget',
              [[sum(r['truth']!='?' and float(r[arm+'_bill'])<=f*float(r['full']) for r in recent)
                for f in (0,1)] for arm in ('cheap','rr','random')],[[160,1184]]*3)
        check('family ratio',517/261,1.9808429118773947)
    print(f'{sum(results)}/{len(results)} checks passed')
    return int(not all(results))
if __name__=='__main__':
    sys.exit(main())

