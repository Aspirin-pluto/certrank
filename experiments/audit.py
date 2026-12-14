"""All competition and generated experiments. Use integer microseconds on competition data."""
from pathlib import Path
from collections import Counter
from itertools import combinations,product
from decimal import Decimal
import csv,json,sys,random,platform,time,argparse
from datetime import datetime,timezone
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'code'))
from certrank.ticks import (bands,state,certify_ticks,bracket,exact_reversal,
                           brute_reversal,reduce_subset)
S=10**6
H=5000*S
FILES={2022:('main-seq.csv','main-clo.csv'),
       2023:('results_main_detailed.csv','results_cloud_detailed.csv'),
       2024:('detailed_main.csv','detailed_cloud.csv')}
PAIR={2022:('Kissat_MAB-HyWalk','kissat_pre'),2023:('SBVA-sbva_cadical','Kissat_MAB_prop'),
      2024:('hKis-bva','Kissat_MAB_ESA')}
TIERS=np.array([10,60,600,3600])*S
ARMS=['cheap','rr','random','expensive','easy','hard']
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(out,name,rows):
    with (out/(name+'.csv')).open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
def load(y,c=0):
    path=ROOT/'data'/'raw'/f'sc{y}'/FILES[y][c]
    with path.open(encoding='utf-8-sig',newline='') as f:
        rd=csv.reader(f)
        head=next(rd)
        body=[r for r in rd if r]
    keys=[r[0] for r in body]
    assert len(set(keys))==len(keys)==400
    labels=[]
    cols=[]
    for j,label in enumerate(head[1:],1):
        if label in ('benchmark','verified-result','claimed-result','vresult','aresult','result'):continue
        x=[Decimal(r[j])*S for r in body]
        assert all(v==int(v) for v in x)
        col=np.array(x,dtype=np.int64)
        cap=1000*S if c else H
        assert ((col>0)&((col<=cap)|(col==cap*2))).all()
        labels.append(label)
        cols.append(col)
    assert len(set(labels))==len(labels)=={2022:(50,2),2023:(42,3),2024:(14,3)}[y][c]
    return keys,labels,np.array(cols).T.copy()
def tally(seq):
    d=Counter(seq)
    return [d[s] for s in 'ABR?']
def reveal(lo,hi,t,ids):
    l,u=lo.copy(),hi.copy()
    l.ravel()[list(ids)]=t.ravel()[list(ids)]
    u.ravel()[list(ids)]=t.ravel()[list(ids)]
    return l,u
def truth_pair(y):
    keys,names,W=load(y)
    j=[names.index(x) for x in PAIR[y]]
    T=np.minimum(W[:,j],H)
    # Count of solved instances' other solvers, larger is easier.
    easy=(np.delete(W,j,axis=1)<H).sum(axis=1)
    if y==2022:
        r=read(ROOT/'data/raw/sc2022/results_main_detailed.csv')
        assert keys==[next(iter(x.values())) for x in r]
        assert np.array_equal(W,np.rint(np.array([[float(x[n]) for n in names] for x in r])*S).astype('int64'))
    return T,easy
def roots(t):
    h,d,_=bands(t,t,S,H)
    ids=np.flatnonzero(np.sign(d[1:])*np.sign(d[:-1])<0)
    assert not (d==0).any()
    return [(h[i]-float(d[i])*(h[i+1]-h[i])/(d[i+1]-d[i]))/S for i in ids]
def released(out,smoke):
    allmain=[];cross=[];sens=[];p={} 
    for y in FILES:
        keys,names,W=load(y)
        T=np.minimum(W,H)
        P=W.sum(axis=0);D=T.sum(axis=0);N=(W<H).sum(axis=0)
        for i,j in combinations(range(len(names)),2):
            t=T[:,[i,j]]
            allmain.append(dict(year=y,A=names[i],B=names[j],mean_sign=np.sign(D[j]-D[i]),
                       par_sign=np.sign(P[j]-P[i]),solve_sign=np.sign(N[i]-N[j]),
                       state=certify_ticks(t,t,30*S,H)))
        hashes,cloud,V=load(y,1)
        assert set(keys)==set(hashes)
        V=V[[hashes.index(k) for k in keys],:]
        for i,j in product(range(len(cloud)),range(len(names))):
            A=V[:,i];B=T[:,j]
            l=np.column_stack((np.minimum(A,1000*S),B))
            u=np.column_stack((np.where(A==2000*S,H,A),B))
            h,L,U=bands(l,u,30*S,H)
            s=state(L,U,0)
            # Cross-track PAR-2 at H with cloud timeouts assumed unresolved to H.
            # For upper difference, every cloud timeout approaches its old cap.
            par_lo=int(P[j]-np.where(A==2000*S,2*H,A).sum())
            par_hi=int(P[j]-l[:,0].sum())
            def definite(x,z):
                return 'A' if x>0 else 'B' if z<0 else '?'
            def claim(x):
                return 'A' if x>0 else 'B' if x<0 else '?'
            row=dict(year=y,cloud=cloud[i],main=names[j],state=s,timeouts=int((A==2000*S).sum()),
                     maxL=L.max()/(400*S),minU=U.min()/(400*S),
                     h_maxL=h[L.argmax()]/S,h_minU=h[U.argmin()]/S,H_lo=L[-1]/(400*S),H_hi=U[-1]/(400*S),
                     fill=claim(L[-1]),at_H=definite(L[-1],U[-1]),par_fill=claim(par_lo),
                     par_H=definite(par_lo,par_hi),
                     rebase=certify_ticks(np.where(l==H,1000*S,l),u,30*S,H),
                     truncate=certify_ticks(np.minimum(l,1000*S),np.where(u>1000*S,H,u),30*S,H))
            # Stress test: if failures convey no lower bound, widen all penalty records.
            weak=l.copy()
            weak[A==2000*S,0]=0
            weak[B==H,1]=0
            row['no_lower']=certify_ticks(weak,u,30*S,H)
            row.update(best_A='',best_R='')
            if s=='?':
                assert (state(L,L,0),state(U,U,0))==('R','A')
                assert L[h<=1000*S].min()>0
                for key,curve,sign in [('A',L,1),('R',U,-1)]:
                    k=int((-sign*curve[-1])//(4000*S))+1
                    row['best_'+key]=k
                    ids=np.flatnonzero((l<u).ravel())
                    for m in (k-1,k):
                        ar=reveal(l,u,l if key=='A' else u,ids[:m])
                        assert certify_ticks(*ar,30*S,H)==('?' if m<k else key)
            cross.append(row)
            for a in [1,30,45,300,1000]:
                _,L,U=bands(l,u,a*S,H)
                for e in [0,.01,.1,.5,1]:
                    sens.append(dict(year=y,cloud=cloud[i],main=names[j],a=a,eps=e,state=state(L,U,round(e*S)*400)))
    save(out,'main_pairs',allmain);save(out,'cross_pairs',cross);save(out,'sensitivity',sens)
    for y in FILES:
        r=[v for v in allmain if v['year']==y]
        p[str(y)]=[len(r),sum(int(v['mean_sign']*v['par_sign']<0) for v in r),
                   sum(int(v['mean_sign']*v['solve_sign']<0) for v in r),sum(int(v['solve_sign']==0) for v in r)]
    p['cross']={k:tally(r[k] for r in cross) for k in ['state','at_H','par_H','rebase','truncate','no_lower']}
    p['unsupported']={k:sum(r[x]!='?' and r[x]!=r[k] for r in cross) for k,x in
                      [('state','fill'),('at_H','fill'),('par_H','par_fill')]}
    p['by_year']={str(y):tally(r['state'] for r in cross if r['year']==y) for y in FILES}
    p['grid']={f'{a}/{e}':tally(r['state'] for r in sens if r['a']==a and r['eps']==e)
               for a in [1,30,45,300,1000] for e in [0,.01,.1,.5,1]}
    t,_=truth_pair(2023)
    sub=t[np.random.default_rng(0).choice(400,80,False)]
    p['roots']=[roots(t),roots(sub)]
    p['D']=[float(np.diff(np.minimum(t,round(x*S)),axis=1).mean()/S) for x in [1,766.3,5000]]
    subset=[]
    for n in [40,80,200]:
        for seed in range(3 if smoke else 500):
            b=t[np.random.default_rng(seed).choice(400,n,False)]
            subset.append(dict(n=n,seed=seed,state=certify_ticks(b,b,S,H),D=np.diff(b,axis=1).mean()/S))
    save(out,'subsets',subset)
    p['subsets']=[tally(r['state'] for r in subset if r['n']==n) for n in (40,80,200)]
    return p

def order(l,u,arm,seed,easy=None):
    ids=list(map(int,np.flatnonzero((l<u).ravel())))
    price=l.ravel()
    if arm=='random':
        rng=np.random.default_rng(seed)
        seq=[]
        while ids:seq.append(ids.pop(int(rng.integers(len(ids)))))
        return seq
    if arm=='rr':
        sides=[sorted((j for j in ids if j%2==s),key=lambda j:price[j]) for s in (0,1)]
        j=int(len(sides[1])>len(sides[0]))
        seq=[]
        while sides[0] and sides[1]:
            seq.append(sides[j].pop(0))
            j=1-j
        return seq+sides[0]+sides[1]
    if arm in ('easy','hard'):
        sign=-1 if arm=='easy' else 1
        return sorted(ids,key=lambda j:(sign*int(easy[j//2]),price[j]))
    return sorted(ids,key=lambda j:price[j],reverse=arm=='expensive')

def run(t,c,a,e,seed,arms,easy=None,oracle=False):
    # Fixed order permits binary search for the first decisive prefix.
    l=np.minimum(t,c)
    u=np.where(t>c,H,t)
    init=certify_ticks(l,u,a,H,e)
    tr=certify_ticks(t,t,a,H,e)
    r=dict(initial=init,truth=tr,m=int((l<u).sum()),full=l[l<u].sum()/S,
           restart=t[l<u].sum()/S,neutral=(l*((l<u)&(t[:,0]==t[:,1])[:,None])).sum()/S)
    for arm in arms:
        seq=order(l,u,arm,seed,easy)
        def test(k):return certify_ticks(*reveal(l,u,t,seq[:k]),a,H,e)
        lo,hi=0,len(seq)
        if init!='?':hi=0
        elif tr=='?':lo=hi
        while lo<hi:
            mid=(lo+hi)//2
            if test(mid)=='?':lo=mid+1
            else:hi=mid
        got=test(lo)
        assert got==tr and (lo==0 or test(lo-1)=='?')
        r[arm]=lo
        r[arm+'_bill']=l.ravel()[seq[:lo]].sum()/S
        r[arm+'_time']=t.ravel()[seq[:lo]].sum()/S
        r[arm+'_state']=got
    if oracle:
        assert tr=='R'
        x,y,z=bracket(l,u,t,a,H,e)
        assert certify_ticks(*reveal(l,u,t,z),a,H,e)=='R'
        h,L,U=bands(*reveal(l,u,t,z),a,H)
        r.update(h_pos=h[L.argmax()]/S,h_neg=h[U.argmin()]/S,
                 maxL=L.max()/(len(t)*S),minU=U.min()/(len(t)*S))
        r.update(kL=len(x),kU=len(y),lower=max(len(x),len(y)),upper=len(z),
                 witness=' '.join(map(str,z)))
    return r

def primary(out,smoke):
    small=[];stress=[];ties=[]
    for y in FILES:
        T,E=truth_pair(y)
        ids=np.random.default_rng(0).choice(400,80,False)
        for seed in range(1 if smoke else 20):
            rng=np.random.default_rng(seed)
            caps=rng.choice(TIERS,size=(2,80)).T
            r=run(T[ids],caps,S,0,seed,ARMS,E[ids],True)
            small.append(dict(year=y,seed=seed,**r))
            ii=np.random.default_rng(10000+seed).choice(400,80,False)
            for mode in ['shuffle','hard_low','hard_high']:
                idx=np.argsort(E[ii],kind='stable')
                c=np.repeat(TIERS,20)
                if mode=='shuffle':np.random.default_rng(20000+seed).shuffle(c)
                if mode=='hard_high':c=c[::-1]
                r=run(T[ii[idx]],np.repeat(c[:,None],2,axis=1),S,0,seed,['cheap','rr'])
                stress.append(dict(year=y,seed=seed,mode=mode,**r))
                restored=c[np.argsort(idx)]
                ctrl=run(T[ii],np.repeat(restored[:,None],2,axis=1),S,0,seed,['cheap','rr'])
                assert ctrl['full']==r['full'] and ctrl['truth']==r['truth']
                ties.append(dict(year=y,seed=seed,mode=mode,**ctrl))
    save(out,'primary',small);save(out,'difficulty',stress)
    save(out,'tie_order',ties)
    return small,stress
def elite(out,smoke):
    _,names,W=load(2023)
    top=np.argsort(W.sum(axis=0),kind='stable')[:10]
    tiers=np.array([500,1250,2500,4000])*S
    rows=[];merged=[]
    for seed in range(1 if smoke else 36):
        cache={a:set() for a in ['cheap','rr','random','full']}
        rng=np.random.default_rng(seed if seed<4 else seed+50000)
        # The first four reproduce the original paired cap arrays.
        # Each additional draw has one vector per solver, shared across its pairs.
        caps=rng.choice(tiers,size=(2 if seed<4 else 10,400)).T
        for x,y in combinations(range(10),2):
            i,j=top[x],top[y]
            t=np.minimum(W[:,[i,j]],H)
            c=caps if seed<4 else caps[:,[x,y]]
            r=run(t,c,30*S,200*S,0 if seed<4 else seed+60000,ARMS[:3])
            rows.append(dict(A=names[i],B=names[j],seed=seed,**r))
            if seed>=4:
                l=np.minimum(t,c)
                u=np.where(t>c,H,t)
                for arm in cache:
                    seq=(np.flatnonzero((l<u).ravel()) if arm=='full' else
                         order(l,u,arm,seed+60000)[:r[arm]])
                    cache[arm].update((int(z)//2,(x,y)[int(z)%2]) for z in seq)
        if seed>=4:
            merged.append(dict(seed=seed,**{arm:sum(int(caps[idx]) for idx in keys)/S for arm,keys in cache.items()}))
        if seed%4==3:print('elite draws',seed+1,flush=True)
    if merged:save(out,'shared',merged)
    save(out,'elite',rows)
    return rows
def other_years(out,smoke):
    rows=[]
    for y in [2022,2024]:
        _,names,W=load(y)
        top=np.argsort(W.sum(axis=0),kind='stable')[:10]
        for seed in range(1 if smoke else 32):
            z=y*100+seed
            caps=np.random.default_rng(z).choice(np.array([500,1250,2500,4000])*S,size=(10,400)).T
            for x,w in combinations(range(10),2):
                i,j=top[x],top[w]
                t=np.minimum(W[:,[i,j]],H)
                r=run(t,caps[:,[x,w]],30*S,200*S,z,['cheap','rr'])
                rows.append(dict(year=y,seed=z,A=names[i],B=names[j],**r))
    save(out,'other_years',rows)

def small_oracles(out,smoke):
    rng=random.Random(20261211);rows=[];tries=0
    while len(rows)<(10 if smoke else 3000):
        tries+=1
        n=rng.randint(3,12)
        def draw(values):return np.array([[rng.choice(values) for _ in range(n)] for _ in range(2)],dtype=np.int64).T.copy()
        t=draw([1,2,3,5,10,15,20,30,40,60])
        c=draw([1,2,3,5,10,20,40,60,100])
        m=int((t>c).sum())
        if m>10 or certify_ticks(t,t,1,100)!='R':continue
        l=np.minimum(t,c);u=np.where(t>c,100,t)
        x,y,z=bracket(l,u,t,1,100)
        dp=exact_reversal(l,u,t,1,100)
        brute=brute_reversal(l,u,t,1,100)
        assert dp==brute and max(len(x),len(y))<=dp<=len(z)<=2*dp
        assert certify_ticks(*reveal(l,u,t,z),1,100)=='R'
        rows.append(dict(trial=tries,m=m,kL=len(x),kU=len(y),ub=len(z),dp=dp,brute=brute))
    save(out,'oracles',rows)
    checks=[]
    for w in [(1,2,3),(1,1,2,3),(2,3,5,7),(1,2,3,4,5)]:
        for k in range(1,len(w)+1):
            for T in range(1,sum(w)):
                case=reduce_subset(w,k,T)
                feasible=any(sum(z)==T for z in combinations(w,k))
                q=exact_reversal(*case)
                assert (q<=len(w)-k)==feasible and q==brute_reversal(*case)
                checks.append(dict(weights=str(w),k=k,target=T,yes=feasible,opt=q))
    save(out,'reduction',checks)
    return dict(kept=len(rows),tries=tries,hit=sum(r['dp']==r['ub'] for r in rows),
        coupled=sum(bool(r['kL']*r['kU']) for r in rows),
        coupled_hit=sum(bool(r['kL']*r['kU']) and r['dp']==r['ub'] for r in rows),
        maxgap=max(r['ub']-r['dp'] for r in rows),
        slack=max(r['dp']-max(r['kL'],r['kU']) for r in rows),reductions=len(checks))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--smoke',action='store_true')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    t0=time.monotonic()
    a.out.mkdir(exist_ok=True,parents=True)
    print(sys.argv,platform.platform(),sys.version,np.__version__,datetime.now(timezone.utc),flush=True)
    raw=released(a.out,a.smoke)
    print(raw,flush=True)
    primary(a.out,a.smoke)
    print('primary OK',flush=True)
    stats=small_oracles(a.out,a.smoke)
    print(stats,flush=True)
    elite(a.out,a.smoke)
    other_years(a.out,a.smoke)
    (a.out/'audit.json').write_text(json.dumps(dict(raw=raw,oracle=stats),indent=2)+'\n')
    print('elapsed seconds',time.monotonic()-t0)

