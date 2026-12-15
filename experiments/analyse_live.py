"""Fixed temporal split. Assess repeat substitution and abstention, conditional on panels."""
from audit import *
from live import schedule,SPECS,sha,SOLVERS
from collections import defaultdict
from fractions import Fraction
def require(test,msg):
    if not test:raise ValueError(msg)
def load_runs(d):
    cfg=json.loads((d/'host.json').read_text())
    profile=cfg['profile']
    f=ROOT/('live_inputs' if profile=='public' else 'data/r3sat120')
    files=sorted(cfg['sha256']);names=cfg['solvers']
    n,r,h,c=SPECS[profile]
    require((len(files),cfg['rounds'],cfg['limit_ms'],cfg['tiers_ms'])==(n,r,h,c) and names==SOLVERS,'profile')
    require(all(sha(f/file)==cfg['sha256'][file] for file in files),'CNF hashes')
    require(cfg['driver']==sha(Path(__file__).with_name('live.py')),'driver version')
    h*=10**6
    T=np.zeros((r,n,3),np.int64)
    C=np.zeros((n,3),np.int64)
    tasks={(t['rep'],t['position']):t for t in schedule(cfg)}
    byfile=defaultdict(set);stats=[]
    data=read(d/'runs.csv')
    require(len(data)==len(tasks),f'Need {len(tasks)} measurements. Received {len(data)}')
    for row in data:
        key=int(row['rep']),int(row['position'])
        spec=tasks.pop(key)
        require(all(row[k]==str(v) for k,v in spec.items()),'schedule mismatch')
        i,j=files.index(row['file']),names.index(row['solver'])
        value=int(row['ns']);l=int(row['cap_ms'])*10**6
        require(0<value<=h and row['status'] in ('SAT','UNSAT','LIMIT'),'invalid time or status')
        if row['status']=='LIMIT':require(value==h,'bad horizon')
        else:
            require(value==int(row['raw_reply_ns']),'mismatched clock')
            byfile[row['file']].add(row['status'])
            if row['file'].startswith('uf'):require(row['status']=='SAT','UF label')
            if row['file'].startswith('uuf'):require(row['status']=='UNSAT','UUF label')
        require(len(byfile[row['file']])<=1,'contradictory SAT status')
        require(int(row['process_ns'])>0 and row['live_event'] in ('pending','reply'),'bad timer')
        T[key[0],i,j]=value
        C[i,j]=l
    require(not tasks and T.min()>0,'incomplete')
    return cfg,files,names,T,C,h,data

def panels(files,profile):
    yield 'whole',np.arange(len(files))
    if profile=='public':
        for family in ['ssa','uf175','uf225','uuf225']:
            yield family,np.array([k for k,v in enumerate(files) if v.startswith(family)])
    elif profile=='extended':
        for i in range(0,len(files),10):yield f'b{i:03d}',np.arange(i,i+10)
def estimates(ref,x,C,h,radius,method):
    mask=ref>C
    l=np.minimum(ref,C)
    u=np.where(mask,h,ref)
    w=radius if method=='band' else 0
    lower=np.maximum(l,x-w)
    upper=np.minimum(u,x+w)
    bad=(lower>upper)&mask
    if method=='naive':
        point=np.where(mask,x,ref)
        return point,point,bad
    return np.where(mask&~bad,lower,l),np.where(mask&~bad,upper,u),bad
def analyze(d,out):
    cfg,files,names,T,C,h,raw=load_runs(d)
    profile=cfg['profile']
    # One pair of calibration passes, independent of all test passes.
    rad=np.quantile(abs(T[1]-T[2]),.95,axis=0,method='higher')
    ref=T[0]
    sample=[];updates=[];decisions=[];counts=[]
    for j,name in enumerate(names):
        rows=[r for r in raw if r['solver']==name]
        pending=[r for r in rows if r['live_event']=='pending']
        extended=[r for r in rows if int(r['ns'])>int(r['cap_ms'])*10**6]
        sel=[r for r in extended if r['status']!='LIMIT']
        sample.append(dict(engine=name,calls=len(rows),sat=sum(r['status']=='SAT' for r in rows),
              unsat=sum(r['status']=='UNSAT' for r in rows),limited=sum(r['status']=='LIMIT' for r in rows),
              pending=len(pending),beyond_cap=len(extended),finished_later=len(sel),
              late_or_early=sum((r['live_event']=='pending')!=(int(r['ns'])>int(r['cap_ms'])*10**6) for r in rows),
              abs_radius_ns=rad[j],process_ns=sum(int(r['process_ns']) for r in rows)))
    for rep in range(3,cfg['rounds']):
        x=T[rep]
        for method in ('naive','point','band'):
            lo,hi,bad=estimates(ref,x,C,h,rad,method)
            inside=(lo<=ref)&(ref<=hi)
            for i,j in zip(*np.where(ref>C)):
                updates.append(dict(rep=rep,file=files[i],engine=names[j],method=method,
                    cap_ns=C[i,j],ref_ns=ref[i,j],new_ns=x[i,j],lower=lo[i,j],upper=hi[i,j],
                    clipped=int(ref[i,j]==h),conflict=int(bad[i,j]),covered=int(inside[i,j]),
                    accepted_covered=int(inside[i,j] and not bad[i,j])))
            for title,idx in panels(files,profile):
                for i,j in combinations(range(3),2):
                    sl=np.ix_(idx,[i,j])
                    for start,eps in product((1,10,50),(0,5)):
                        a=h*start//100;e=h*len(idx)*eps//1000
                        label=certify_ticks(ref[sl],ref[sl],a,h,e)
                        v=certify_ticks(lo[sl],hi[sl],a,h,e)
                        if inside[sl].all():require(v=='?' or label==v,'soundness')
                        decisions.append(dict(rep=rep,A=names[i],B=names[j],method=method,panel=title,n=len(idx),
                                a_pct=start,eps_permille=eps,ref=label,decision=v,
                                all_inside=int(inside[sl].all()),strict=int(v!='?'),
                                wrong=int(v!='?' and v!=label),different_strict=int(v!='?' and label!='?' and v!=label)))
    for method in ('naive','point','band'):
        for level in ('whole','blocks'):
            for scope in ('grid','primary'):
                z=[v for v in decisions if v['method']==method and (v['panel']=='whole')==(level=='whole') and
                   (scope=='grid' or (v['a_pct']==10 and v['eps_permille']==0))]
                if not z:continue
                counts.append(dict(method=method,level=level,scope=scope,n=len(z),claims=sum(v['strict'] for v in z),
                  wrong=sum(v['wrong'] for v in z),different_strict=sum(v['different_strict'] for v in z),
                  ref_open=sum(v['ref']=='?' for v in z),abstain=sum(v['decision']=='?' for v in z)))
    coverage=[]
    for method in ('naive','point','band'):
        for cohort in ('all','finite','horizon'):
            z=[x for x in updates if x['method']==method and (cohort=='all' or bool(x['clipped'])==(cohort=='horizon'))]
            coverage.append(dict(method=method,cohort=cohort,n=len(z),covered=sum(v['covered'] for v in z),
                conflict=sum(v['conflict'] for v in z),accepted_covered=sum(v['accepted_covered'] for v in z)))
    out.mkdir(exist_ok=True,parents=True)
    for key,rows in [('engines',sample),('replacements',updates),('labels',decisions),('totals',counts),('coverage',coverage)]:
        if rows:save(out,key,rows)
    print(profile,'measured',len(raw),'censored',sum(v['limited'] for v in sample),'post-cap completions',sum(v['finished_later'] for v in sample))
    for v in counts:
        if v['scope']=='grid':print(v)
    for v in coverage:
        if v['cohort']=='finite':print(v)
    return sample,counts,coverage
if __name__=='__main__':analyze(Path(sys.argv[1]),Path(sys.argv[2]))
