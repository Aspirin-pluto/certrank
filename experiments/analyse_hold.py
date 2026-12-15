"""Replay every logged prefix. Truth is consulted only after checking the stop."""
from audit import *
from hold import END,START,NS,plan,DIR,HERE,STAGES
from live import sha
def history(case,data):
    assert case['id']==data['case']
    seq=data['resume_order'];bought=data['queried'];records=data['records']
    assert len(records)==len(case['items'])
    for e,r in zip(case['items'],records):
        assert all(r[k]==v for k,v in e.items())
        assert r['total_ns']==min(END,r['end_raw_ns']) and 0<r['total_ns']<=END
        assert (r['status']=='LIMIT')==(r['total_ns']==END)
        if r['initial']=='PAUSED':
            assert 0<r['first_ns']<=r['total_ns'] and r['first_ns']<END
            assert r['restart_ns']==min(END,r['restart_raw_ns'])
            assert r['phase']==('query' if r['index'] in bought else 'shadow')
        else:
            assert r['status']==r['initial'] and r['first_ns']==r['end_raw_ns']
    assert seq==sorted([i for i,r in enumerate(records) if r['initial']=='PAUSED'],key=lambda i:(records[i]['cap_ns'],i))
    assert bought==seq[:len(bought)] and sorted(seq)==sorted(data['restart_order'])
    def col(k):return np.array([r[k] for r in records],dtype=np.int64).reshape(-1,2)
    l=np.minimum(col('first_ns'),END);t=col('total_ns')
    u=l.copy();u.ravel()[seq]=END
    def verdict(x):return certify_ticks(*x,START,END)
    actual=[verdict(reveal(l,u,t,bought[:k])) for k in range(len(bought)+1)]
    assert actual==data['states'] and set(actual[:-1])<={'?'}
    truth=verdict((t,t))
    assert actual[-1]==truth==data['truth'] and (truth!='?' or bought==seq)
    # A fresh launch cannot amend an interval when the launch ends before its lower bound.
    x,z=l.copy(),u.copy()
    restart_conflicts=0
    for i in seq:
        val=records[i]['restart_ns']
        if val<l.flat[i]:restart_conflicts+=1
        else:x.flat[i]=z.flat[i]=val
    substitute=verdict((x,z))
    f,L,U=bands(l,u,START,END)
    return dict(id=case['id'],family=case['panel'][:-1],panel=case['panel'],rep=case['rep'],
                A=records[0]['solver'],B=records[1]['solver'],n=len(l),initial=actual[0],truth=truth,
                positive_missing=int(L.max()<=0),negative_missing=int(U.min()>=0),
                paused=len(seq),bought=len(bought),shadow=len(seq)-len(bought),
                history_ns=data['opentime'],decision_ns=data['decision_wall_ns'],
                planned_query_cap_ns=sum(records[i]['cap_ns'] for i in bought),
                active_query_ns=sum(records[i]['total_ns']-records[i]['first_ns'] for i in bought),
                active_all_ns=sum(records[i]['total_ns']-records[i]['first_ns'] for i in seq),
                query_wall_ns=sum(records[i]['resume_wall_ns'] for i in bought),
                all_resume_wall_ns=sum(records[i]['resume_wall_ns'] for i in seq),
                restart_query_ns=sum(records[i]['restart_ns'] for i in bought),
                restart_query_process_ns=sum(records[i]['restart_wall_ns'] for i in bought),
                restart_conflicts=restart_conflicts,substitute=substitute,
                unsupported=int(substitute!='?' and substitute!=truth))
def summarise(d,out):
    cfg=json.loads((d/'plan.json').read_text())
    tasks=list(plan(cfg['rounds']))
    if cfg['smoke']:tasks=tasks[:2]
    assert tasks==cfg['schedule'] and cfg['hashes']=={p.name:sha(p) for p in DIR.glob('*.cnf')}
    assert cfg['limit_ns']==END and cfg['start_ns']==START and cfg['tiers_ms']==STAGES
    assert all(sha(HERE/f)==v for f,v in cfg['sources'].items())
    rows=[];updates=[];seen={}
    for c in tasks:
        r=json.loads((d/(c['id']+'.json')).read_text())
        rows.append(history(c,r))
        for t in r['records']:
            ans=seen.setdefault(t['file'],set())
            for k in ('status','restart_status'):
                if t.get(k) in ('SAT','UNSAT'):ans.add(t[k])
            if t['file'].startswith('uf'):assert ans<={'SAT'}
            if t['file'].startswith('uuf'):assert ans<={'UNSAT'}
            assert len(ans)<=1
            if t['initial']=='PAUSED':
                updates.append(dict(id=c['id'],index=t['index'],file=t['file'],solver=t['solver'],phase=t['phase'],
                    cap_ns=t['cap_ns'],first_ns=t['first_ns'],total_ns=t['total_ns'],status=t['status'],
                    delayed_ns=t['first_ns']-t['cap_ns'],active_ns=t['total_ns']-t['first_ns'],
                    wall_ns=t['resume_wall_ns'],restart_ns=t['restart_ns'],restart_wall_ns=t['restart_wall_ns'],
                    restart_early=int(t['restart_ns']<t['first_ns'])))
    out.mkdir(exist_ok=True,parents=True)
    save(out,'online',rows)
    if updates:save(out,'paused',updates)
    table=[]
    for name in ['all']+sorted(set(r['family'] for r in rows)):
        block=[r for r in rows if name=='all' or r['family']==name]
        if not block:continue
        entry=dict(family=name,comparisons=len(block),calls=sum(r['n']*2 for r in block),
            initial=sum(r['initial']!='?' for r in block),settled=sum(r['truth']!='?' for r in block),
            reversals=sum(r['truth']=='R' for r in block),
            coupled=sum(r['truth']=='R' and r['positive_missing'] and r['negative_missing'] for r in block),
            earlier=sum(r['initial']=='?' and 0<r['bought']<r['paused'] for r in block))
        for k in ['paused','bought','shadow','restart_conflicts','unsupported','history_ns','decision_ns',
                  'query_wall_ns','all_resume_wall_ns','active_query_ns','active_all_ns','restart_query_ns','restart_query_process_ns']:
            entry[k]=sum(r[k] for r in block)
        table.append(entry)
    save(out,'online_totals',table)
    print(table[0])
    if updates:print('Pause counts',Counter(r['status'] for r in updates),'delay in ms',np.percentile([r['delayed_ns']/NS for r in updates],[0,50,95,100]))
    return rows
if __name__=='__main__':summarise(Path(sys.argv[1]),Path(sys.argv[2]))
