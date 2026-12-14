"""Paired contrasts with an explicit resampling unit. Raw clocks stay separate."""
import numpy as np
import json,sys
from audit import ROOT,Path,ARMS,read,tally

def select(rows,**conditions):
    return [r for r in rows if all(r[k]==str(v) for k,v in conditions.items())]
def col(rows,k):
    return np.array([float(r[k]) for r in rows])
def avg(rows,k):
    return float(col(rows,k).mean())
def ci(x):
    x=np.array(x)
    boot=np.random.default_rng(20261214).choice(x,(20000,len(x))).mean(axis=1)
    return [round(v,8) for v in (x.mean(),*np.quantile(boot,[.025,.975]))]
def groups(rows,fn):
    d={}
    for r in rows:d.setdefault(fn(r),[]).append(r)
    return list(d.values())
def savings(r,k,l):
    return 100*(1-avg(r,k)/avg(r,l))
def summarize(out,raw=ROOT/'results'):
    a=read(out/'primary.csv')
    b=read(out/'difficulty.csv')
    d={}
    tie=read(out/'tie_order.csv')
    for y in (2022,2023,2024):
        r=select(a,year=y)
        assert len(r)==20 and all(v['lower']==v['upper'] and v['truth']=='R' for v in r)
        v={k:avg(r,k) for k in ['kL','kU','upper','full','restart','neutral','m']}
        for arm in ARMS:
            v[arm]=[avg(r,arm+s) for s in ('','_bill','_time')]
        v['spend']=[[100*v[s][1]/v['full'],100*v[s][2]/v['restart'],
                     100*(v[s][2]-v[s][1])/(v['restart']-v['full'])] for s in ['cheap','rr']]
        v['diff']=[ci(col(r,'cheap'+s)-col(r,'rr'+s)) for s in ('','_bill','_time')]
        for mode in ['shuffle','hard_low','hard_high']:
            g=select(b,year=y,mode=mode)
            ctrl=select(tie,year=y,mode=mode)
            v[mode+'_restored']=savings(ctrl,'cheap_bill','rr_bill')
            v[mode]=[avg(g,'cheap'),savings(g,'cheap_bill','full'),savings(g,'cheap_bill','rr_bill'),
                     sum(q['truth']!='?' for q in g)]
        d[str(y)]=v
    elite=read(out/'elite.csv')
    old=[r for r in elite if int(r['seed'])<4]
    new=[r for r in elite if int(r['seed'])>=4]
    v=d['elite']={'initial':tally(r['initial'] for r in old),'truth':tally(r['truth'] for r in old)}
    for s in ['cheap','rr','random']:
        v[s]=[avg(old,s),float(np.median(col(old,s))),avg(old,s+'_bill'),avg(old,s+'_time')]
        assert all(r[s+'_state']==r['truth'] for r in elite)
    v['full']=[avg(old,'full'),avg(old,'restart')]
    pairs=[g for g in groups(old,lambda r:(r['A'],r['B'])) if avg(g,'rr')>0]
    v['pairs']=len(pairs)
    for q in ['rr','random']:
        v['vs_'+q]=[ci([savings(g,'cheap'+s,q+s) for g in pairs]) for s in ('','_bill','_time')]
    batches=groups(new,lambda r:r['seed'])
    names=sorted({r[k] for r in new for k in ('A','B')})
    assert len(batches)==32 and all(len(g)==45 for g in batches)
    v['half_budget']=[sum(r['truth']!='?' and 2*float(r[k+'_bill'])<=float(r['full']) for r in new) for k in ['cheap','rr','random']]
    wins,losses,_,ties=tally('A' if float(r['cheap_bill'])<float(r['rr_bill']) else 'B' if float(r['cheap_bill'])>float(r['rr_bill']) else '?' for r in new)
    v['bill_wtl']=dict(wins=wins,ties=ties,losses=losses)
    shared=read(out/'shared.csv')
    v['shared']=[avg(shared,x) for x in ['cheap','rr','random','full']]
    v['shared_ci']=ci(100*(1-col(shared,'cheap')/col(shared,'rr')))
    v['batch']={}
    for q in ['rr','random']:
        for s in ('','_bill','_time'):
            def metric(g):return savings(g,'cheap'+s,q+s)
            draws=[metric(g) for g in batches]
            loo=[np.mean([metric([r for r in g if x not in [r['A'],r['B']]]) for g in batches]) for x in names]
            v['batch'][q+s]=[ci(draws),min(loo),max(loo),sum(x>0 for x in draws)]
    d['other_years']={}
    for y in (2022,2024):
        panel=select(read(out/'other_years.csv'),year=y)
        chunks=groups(panel,lambda r:r['seed'])
        assert len(chunks)==32 and all(len(c)==45 for c in chunks)
        d['other_years'][str(y)]={s:ci([savings(c,'cheap'+s,'rr'+s) for c in chunks])
                                  for s in ('','_bill','_time')}
        d['other_years'][str(y)]['truth']=tally(r['truth'] for r in panel)
    pc=read(raw/'short_proxy.csv')
    wc=read(raw/'short_wall.csv')
    assert len(wc)==120 and len(pc)==840 and all(int(r['killed'])==0 for r in wc)
    assert len({r['inst'] for r in wc})==120
    d['short']=[]
    walls=col(wc,'wall')
    for c in (.05,.1,.2,.5,1,2,4):
        proxy=[float(r['T'])/c for r in pc if float(r['cap'])==c and int(r['censored'])]
        x=walls[walls>c]/c
        d['short'].append([c,len(proxy),np.median(proxy),len(x),*np.quantile(x,[.25,.5,.75]),x.max()])
    d['overhead']=np.median(walls-col(wc,'dt'))
    if (raw/'clock.csv').exists():
        w=read(raw/'clock.csv')
        d['long']=[len(w),sum(r['status']=='timeout' for r in w),sum(r['status']=='SAT' for r in w),
                   sum(r['status']=='UNSAT' for r in w)]
        d['long_tiers']=[]
        for c in (1,10,30,60):
            x=np.minimum(col(w,'wall'),120)
            x=x[x>c]
            if len(x):d['long_tiers'].append([c,len(x),np.median(x/c)])
    return d
if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results'
    d=summarize(out)
    (out/'summary.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    for k,v in d.items():print(k,v)

