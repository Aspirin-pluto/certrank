"""Analyse clipped solver clocks. No repeat is assumed to reveal the reference trajectory."""
from audit import *
from itertools import combinations
import hashlib
def analyse(path,out):
    meta=json.loads((path/'host.json').read_text())
    data=read(path/'runs.csv')
    files=sorted(meta['sha256'])
    sv=meta['solvers']
    limit=round(meta['limit']*10**9)
    T=np.zeros((meta['rounds'],len(files),len(sv)),dtype=np.int64)
    status={f:set() for f in files}
    for row in data:
        key=int(row['rep']),files.index(row['file']),sv.index(row['solver'])
        assert not T[key] and 0<int(row['ns'])<=limit
        T[key]=int(row['ns'])
        if row['status']!='LIMIT':status[row['file']].add(row['status'])
    assert T.min()>0 and all(len(x)<=1 for x in status.values())
    details=[];measurements=[];comparisons=[]
    for i,name in enumerate(sv):
        v=T[:,:,i]
        for j,f in enumerate(files):
            x=v[:,j]
            details.append(dict(file=f,solver=name,limit_count=int((x==limit).sum()),
                            median_ns=np.median(x),range_ns=np.ptp(x),cv=x.std(ddof=1)/x.mean()))
    # Use only within-calibration differences, independent of the reference.
    rad=np.quantile(abs(T[1]-T[2]),.95,axis=0,method='higher')
    for i,j in combinations(range(len(sv)),2):
        pair=T[:,:,[i,j]].copy()
        t=pair[0]
        for cap in (5,25,50):
            c=limit*cap//100
            unknown=t>c
            l=np.minimum(t,c)
            u=np.where(unknown,limit,t)
            for rep in range(3,len(T)):
                x=pair[rep]
                for method in ('raw','point','interval'):
                    w=rad[[i,j]] if method=='interval' else 0
                    lower=np.maximum(l,x-w)
                    upper=np.minimum(u,x+w)
                    reject=(lower>upper)&unknown
                    if method=='raw':
                        q=np.where(unknown,x,t);r=q
                    else:
                        q=np.where(unknown&~reject,lower,l)
                        r=np.where(unknown&~reject,upper,u)
                    cover=(q<=t)&(t<=r)
                    info=dict(A=sv[i],B=sv[j],rep=rep,cap_pct=cap,method=method)
                    measurements.append(dict(**info,radius_A_ns=rad[i],radius_B_ns=rad[j],
                                unknown=unknown.sum(),below=((x<c)&unknown).sum(),conflicts=reject.sum(),
                                covered=(unknown&cover).sum(),accepted_covered=(unknown&~reject&cover).sum()))
                    blocks=[(0,len(t))]+[(p,p+10) for p in range(0,len(t)-9,10) if len(t)>10]
                    for a_pct,eps_permille in product((1,10,50),(0,5)):
                        a=limit*a_pct//100
                        for start,end in blocks:
                            idx=slice(start,end)
                            e=limit*eps_permille*(end-start)//1000
                            ref=certify_ticks(t[idx],t[idx],a,limit,e)
                            decision=certify_ticks(q[idx],r[idx],a,limit,e)
                            if cover[idx].all():assert decision=='?' or decision==ref
                            comparisons.append(dict(**info,a_pct=a_pct,eps_permille=eps_permille,
                                 start=start,n=end-start,ref=ref,decision=decision,covered=int(cover[idx].all()),
                                 disagreement=int(decision!='?' and decision!=ref),
                                 opposite=int(decision!='?' and ref!='?' and decision!=ref)))
    out.mkdir(parents=True,exist_ok=True)
    save(out,'variability',details);save(out,'updates',measurements);save(out,'decisions',comparisons)
    print('Radii (ns)',rad,'limits',sum(r['status']=='LIMIT' for r in data),'total process s',sum(int(r['process_ns']) for r in data)/1e9)
    for s in sv:
        z=[v for v in details if v['solver']==s]
        print(s,'always limited',sum(v['limit_count']==len(T) for v in z),
             'sometimes',sum(0<v['limit_count']<len(T) for v in z),
             'median CV outside limits',np.median([v['cv'] for v in z if not v['limit_count']]))
    for mode in ('raw','point','interval'):
        z=[v for v in measurements if v['method']==mode]
        print(mode,{k:int(sum(v[k] for v in z)) for k in ['unknown','below','conflicts','covered','accepted_covered']})
        for n in set(v['n'] for v in comparisons):
            z=[v for v in comparisons if v['method']==mode and v['n']==n]
            print(n,len(z),Counter(v['decision'] for v in z),sum(v['disagreement'] for v in z),sum(v['opposite'] for v in z))
if __name__=='__main__':analyse(Path(sys.argv[1]),Path(sys.argv[2]))

