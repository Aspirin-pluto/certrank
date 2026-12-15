"""Pair only equal workload identities. Machines define different timing distributions."""
from analyse_live import load_runs,panels,require
from audit import *
def compare(a,b,out):
    out.mkdir(exist_ok=True,parents=True)
    contrasts=[];decisions=[]
    for profile in ['extended','public']:
        if not (b/profile/'runs.csv').is_file():continue
        A,files,names,T,C,H0,_=load_runs(a/profile)
        B,files2,names2,U,C2,H1,_=load_runs(b/profile)
        require(A['host']!=B['host'],'Use distinct host aliases')
        for field in ['sha256','tiers_ms','profile','rounds','solvers','params','cap_seed','shuffle_seed','pysat','limit_ms','driver']:
            require(A[field]==B[field],f'mismatched {field}')
        require(np.array_equal(C,C2) and H0==H1 and files==files2,'Mismatch')
        for j,name in enumerate(names):
            t=T[:,:,j];u=U[:,:,j]
            solved=(t<H0)&(u<H0)
            # One summary per formula before taking the median across formulas.
            ratios=[np.median(u[:,i][solved[:,i]]/t[:,i][solved[:,i]]) for i in range(t.shape[1]) if solved[:,i].any()]
            contrasts.append(dict(profile=profile,solver=name,left=A['host'],right=B['host'],left_jobs=A['workers'],
                 right_jobs=B['workers'],paired=t.size,finite_both=solved.sum(),formulas=len(ratios),
                 median_ratio_right_left=np.median(ratios) if ratios else '',both_limit=((t==H0)&(u==H0)).sum(),
                 only_left_limit=((t==H0)&(u<H0)).sum(),only_right_limit=((t<H0)&(u==H0)).sum()))
        for rep in range(len(T)):
            for title,idx in panels(files,profile):
                for i,j in combinations(range(3),2):
                    key=np.ix_(idx,[i,j])
                    for start,eps in product((1,10,50),(0,5)):
                        labels=[certify_ticks(z[key],z[key],start*H0//100,H0,len(idx)*eps*H0//1000) for z in (T[rep],U[rep])]
                        decisions.append(dict(profile=profile,panel=title,rep=rep,A=names[i],B=names[j],start_pct=start,
                           eps_permille=eps,left=labels[0],right=labels[1],both_strict=int('?' not in labels),
                           changed=int(labels[0]!=labels[1])))
    if contrasts:
        save(out,'paired_hosts',contrasts);save(out,'host_decisions',decisions)
    blocks=[]
    for group in ['hold','competition']:
        if not (b/group/'online.csv').is_file():continue
        pa,pb=[json.loads((p/group/'plan.json').read_text()) for p in (a,b)]
        for name in ['schedule','hashes','sources','start_ns','limit_ns','tiers_ms','pysat']:
            require(pa[name]==pb[name],f'different paused protocols {name}')
        l,r=[read(p/group/'online.csv') for p in (a,b)]
        require(len(l)==len(r)==len(pa['schedule']),'Incomplete paired history')
        for v,w in zip(l,r):
            require(v['id']==w['id'],'Order')
            blocks.append(dict(group=group,id=v['id'],family=v['family'],left_label=v['truth'],right_label=w['truth'],
                left_paused=v['paused'],right_paused=w['paused'],left_calls=v['bought'],right_calls=w['bought']))
    if blocks:save(out,'host_pause',blocks)
    print('Paired:',len(decisions),'label settings and',len(blocks),'paused batches. Interpret as machine and load together.')
if __name__=='__main__':compare(*map(Path,sys.argv[1:4]))
