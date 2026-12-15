"""Panel denominators, sensitivity, shared favourable-answer frontier, single-score check."""
from joint import *
def census(out):
    out.mkdir(parents=True,exist_ok=True)
    rows=[];sens=[];coverage=[];cuts=[]
    for y in FILES:
        names,T,_=panel(y,400)
        for i,j in combinations(range(len(names)),2):
            t=T[:,[i,j]]
            for a in (1,30,45,300,1000):
                _,L,U=bands(t,t,a*S,H)
                for e in (0,.01,.1,.5,1):
                    sens.append(dict(year=y,i=i,j=j,a=a,eps=e,state=state(L,U,round(e*S)*400)))
            row=dict(year=y,i=i,j=j,A=names[i],B=names[j],selected=int(set(PAIR[y])=={names[i],names[j]}))
            for n in (80,400):
                l,u,t=inputs(y,n,i,j)
                row[f'state{n}_a1']=certify_ticks(t,t,S,H)
                for mode in ('mixed','high'):
                    l,u,t=inputs(y,n,i,j,mode=mode)
                    _,L,U=bands(l,u,30*S,H)
                    _,D,_=bands(t,t,30*S,H)
                    for e in (0,.5):
                        prefix=f'{n}_{mode}_{e}'
                        margin=round(n*e*S)
                        row[prefix+'_truth']=state(D,D,margin)
                        row[prefix+'_missing']=int(L.max()<=margin)+int(U.min()>=-margin)
                        row[prefix+'_initial']=state(L,U,margin)
            rows.append(row)
    save(out,'census',rows);save(out,'main_grid',sens)
    cross=read(ROOT/'results/cross_pairs.csv')
    curves=[]
    for y in FILES:
        keys,names,W=load(y)
        hashes,solvers,V=load(y,1)
        V=V[[hashes.index(k) for k in keys]]
        for i,j in product(range(len(solvers)),range(len(names))):
            x=V[:,i]
            t=np.minimum(W[:,j],H)
            l=np.minimum(x,1000*S)
            u=np.where(x==2000*S,H,x)
            for h in (30,1000,5000):
                # Two rows, ES tail mass n, strict top-one without tie breaking.
                best,worst=[np.minimum(r,h*S).sum() for r in (l,u)]
                main=np.minimum(t,h*S).sum()
                cut='A' if worst<main else 'B' if main<best else '?'
                L=(np.minimum(t,h*S)-np.minimum(u,h*S)).sum()
                U=(np.minimum(t,h*S)-np.minimum(l,h*S)).sum()
                assert cut==('A' if L>0 else 'B' if U<0 else '?')
                cuts.append(dict(year=y,i=i,j=j,h=h,cut=cut))
            ref=next(r for r in cross if int(r['year'])==y and r['cloud']==solvers[i] and r['main']==names[j])
            assert cut==ref['at_H']
            if ref['state']=='?':
                assert y==2022 and solvers[i]=='paracooba'
                curves.append((t,int(ref['best_A']),int(ref['best_R'])))
                lo,hi=l,u
    ids=np.flatnonzero(lo<hi)
    assert len(ids)==179 and len(curves)==38
    for k in range(len(ids)+1):
        win=rev=0
        for t,bw,br in curves:
            for endpoint,threshold,label in ((lo,bw,'A'),(hi,br,'R')):
                l,u=lo.copy(),hi.copy()
                l[ids[:k]]=u[ids[:k]]=endpoint[ids[:k]]
                s=certify_ticks(np.column_stack((l,t)),np.column_stack((u,t)),30*S,H)
                assert s==(label if k>=threshold else '?')
                win+=int(s=='A');rev+=int(s=='R')
        assert win==38 or rev==0
        coverage.append(dict(k=k,all_fast=win,all_slow=rev,max_settled=win))
    save(out,'frontier',coverage);save(out,'cuts',cuts)
if __name__=='__main__':census(Path(sys.argv[1]))
