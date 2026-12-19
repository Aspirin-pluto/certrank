"""Check the keyed joins, replay all three heuristic sets, generate the paper tables and figure data."""
import sys,csv,json,statistics,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'par2'))
import par2_exact as ex
import numpy as np
def readcsv(path):
    with (ROOT/path).open() as f:return list(csv.DictReader(f))
def key(r):return tuple(int(r[z]) for z in ('year','i','j'))
def fmt(x):
    if type(x)==float and x.is_integer():x=int(x)
    return f'{x:,}'.replace(',',r'\,')
def tex(name,matrix):
    text=''.join(' & '.join(fmt(num) if not isinstance(num,str) else num for num in row)+r'\\'+'\n' for row in matrix)
    (ROOT/'tables'/name).write_text(text)
def compute():
    (ROOT/'tables').mkdir(exist_ok=True)
    source=readcsv('par2/results/pairs.csv')
    rounds={key(a):a for a in readcsv('results/window_round.csv')}
    two={key(a):a for a in map(json.loads,(ROOT/'par2/results/continuous.jsonl').read_text().splitlines())}
    assert len(source)==len(rounds)==len(set(map(key,source)))==1173 and len(two)==280
    joined=[]
    grid=np.array([30,60,100,300,1000,5000],dtype=np.int64)*ex.S
    cross={'missed_grid':0,'missed_grid_neither':0}
    panel={}
    for year in ex.FILES:
        _,tt=ex.load(lambda p:(ROOT/p).read_text(encoding='utf-8-sig'),year)
        panel[year]=[int((tt<=60*ex.S).sum()),int(((tt>60*ex.S)&(tt<=ex.H)).sum()),int((tt>ex.H).sum())]
    for r,z in zip(source,ex.eligible(ROOT),strict=True):
        assert key(r)==z[:3]
        t=z[-1]; late=(ex.S*60<t)&(t<=ex.H)
        a=rounds[z[:3]]
        v=ex.curves(t,grid,'par2')[:,:len(grid)]
        diff=v[1]-v[0]
        if diff.max()<=0 or diff.min()>=0:
            cross['missed_grid']+=1
            cross['missed_grid_neither']+=int(r['initial_signs']=='0')
        row={s:int(r[s]) for s in ['year','i','j','initial_signs','m','peak','free','saving']}
        row.update({s:int(a[s]) for s in ['independent','reuse','rounded','kpos','kneg']})
        assert row['initial_signs']==2-int(a['missing']) and row['m']==late.sum()==int(a['masked'])
        # Replay stored record IDs without building any search coefficients.
        for label,col in [('union','independent'),('reuse','reuse'),('round','rounded')]:
            ids=list(map(int,a[label+'_ids'].split()))
            assert len(set(ids))==len(ids)==row[col] and set(ids)<=set(np.flatnonzero(late))
            hidden=late.copy();hidden.flat[ids]=False
            for side,d in enumerate('pq'):
                b=int(a[label+'_'+d+'801']); assert 30*ex.S*801<=b<=ex.H*801
                def score(i,end):
                    v=np.where(hidden[:,i],end,t[:,i])*801
                    return int(np.where(v<=b,v,2*b).sum())
                assert score(1-side,60*ex.S+1)-score(side,ex.H)>400*ex.S*801
        f=row['free'];u=row['independent'];b=row['reuse'];c=row['rounded']
        assert f<=c<=f+1 and c<=b<=u<=2*f and f<=row['peak']
        if row['initial_signs']==0:
            site=two[key(row)]
            assert (site['kp'],site['kq'])==(row['kpos'],row['kneg'])
            row['individual']=site['k']
            assert f<=row['individual']<=u
        else:
            assert f==u==max(row['kpos'],row['kneg'])
            row['individual']=f
        joined.append(row)
    with (ROOT/'results/paired.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(joined[0]));w.writeheader();w.writerows(joined)
    def years(g):return [[a for a in g if a['year']==y] for y in range(2021,2025)]+[g]
    def total(g,k):return sum(a[k] for a in g)
    joint=[a for a in joined if not a['initial_signs']]
    full,sub=[],[]
    for y,a,b in zip([2021,2022,2023,2024,'All'],years(joined),years(joint)):
        full.append([str(y),len(a),len(b),total(a,'peak'),total(a,'free'),sum(r['saving']>0 for r in a),
                     statistics.median(r['saving'] for r in a)])
        sub.append([str(y),len(b)]+[total(b,x) for x in ('peak','individual','independent','reuse','rounded','free')])
    assert full[-1]==['All',1173,280,409088,309728,1135,80]
    assert sub[-1]==['All',280,102634,107918,109931,89053,88345,88249]
    tex('allpairs.tex',full);tex('joint.tex',sub)
    d=json.loads((ROOT/'results/background.json').read_text())
    byyear=json.loads((ROOT/'results/metric_alignment.json').read_text())
    grid=[]
    for yr in ('2021','2022','2023','2024'):
        b=byyear[yr];a=d['shortlist'][yr]
        grid.append([yr,b['solvers'],b['pairs'],b['reversals']['par2'],b['continuous']['par2'],a['size'],a['omitted_unique_winners'],'%.2f'%a['budget_length_above_loss_s']['1']])
    tex('grid.tex',grid)
    deltas={}
    for name in ('peak','individual','independent','reuse','rounded'):
        g=[r[name]-r['free'] for r in joint]
        deltas[name]=dict(total=sum(g),matched=g.count(0),extra=max(g),median=statistics.median(g))
    adds=sum(int(a['reuse']>a['rounded']) for a in joint)
    assert adds==149 and deltas['rounded']['matched']==184
    out=dict(excess= deltas,rounding_improves_reuse=adds,
        by_missing_signs={str(k):[len(g),total(g,'peak'),total(g,'free'),sum(r['saving']>0 for r in g)] for k in range(3) for g in [[a for a in joined if 2-a['initial_signs']==k]]})
    assert cross==dict(missed_grid=149,missed_grid_neither=22)
    out['intersection']=cross
    out['panel_early_late_failed']=panel
    out['withheld_joint']=total(joint,'m')
    out['cheaper_restricted_total']=sum(min(a['peak'],a['individual']) for a in joint)
    out['better_than_both']=sum(min(a['peak'],a['individual'])>a['free'] for a in joint)
    assert (out['withheld_joint'],out['cheaper_restricted_total'],out['better_than_both'])==(125020,96749,228)
    (ROOT/'results/comparisons.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out)
if __name__=='__main__':compute()
