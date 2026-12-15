"""Non-clairvoyant shared policies, evaluated in twenty rounds of equal query capacity."""
from audit import *
from summarize import ci
pairs=list(combinations(range(10),2))
arms=('global','cycle','degree')
def choose(l,u,active,arm,quota):
    # Takes only the visible bounds and open pair indices.
    deg=np.bincount([s for k in active for s in pairs[k]],minlength=10)
    z=np.flatnonzero(((l<u)&(deg>0)).ravel())
    price=l.ravel()[z]//S
    solver=z%10
    if arm=='cycle':
        # Cheapest per solver, interleaved. Restart the cycle at each batch.
        rank=np.empty(len(z),dtype=int)
        for s in range(10):
            idx=np.flatnonzero(solver==s)
            rank[idx[np.argsort(price[idx],kind='stable')]]=np.arange(len(idx))
        key=np.lexsort((solver,rank))
    elif arm=='degree':
        # All four prices divide 20000. Higher benefit per unit of cap first.
        key=np.lexsort((z,price,-deg[solver]*(20000//price)))
    else:key=np.lexsort((z,price))
    return z[key[:quota]]

def policy(t,c,arm,truth):
    l=np.minimum(t,c).copy(order='C')
    u=np.where(t>c,H,t).copy(order='C')
    m=int((l<u).sum())
    active=set(range(45))
    billed=restart=count=0
    track=[]
    for k in range(21):
        if k:
            z=choose(l,u,active,arm,k*m//20-count)
            count+=len(z)
            billed+=int(l.ravel()[z].sum())
            answer=t.ravel()[z]
            restart+=int(answer.sum())
            u.ravel()[z]=l.ravel()[z]=answer
        for idx in list(active):
            p=list(pairs[idx])
            s=certify_ticks(l[:,p],u[:,p],30*S,H,200*S)
            if s!='?':
                assert s==truth[idx]
                active.remove(idx)
        track.append(dict(arm=arm,pct=5*k,settled=45-len(active),count=count,
                      cap=billed/S,restart=restart/S,resume=(restart-billed)/S))
    assert len(active)==truth.count('?')
    assert all(not (l[:,list(pairs[i])]<u[:,list(pairs[i])]).any() for i in active)
    return track

def shared(out):
    out.mkdir(parents=True,exist_ok=True)
    src=ROOT/'results'
    base=read(src/'other_years.csv')+[dict(year='2023',**v) for v in read(src/'elite.csv') if int(v['seed'])>=4]
    cache=[];progress=[];effects=[]
    for y in FILES:
        _,names,W=load(y)
        top=np.argsort(W.sum(0),kind='stable')[:10]
        t=np.ascontiguousarray(np.minimum(W[:,top],H))
        truth=[certify_ticks(t[:,[i,j]],t[:,[i,j]],30*S,H,200*S) for i,j in pairs]
        for z in range(32):
            seed=50004+z if y==2023 else 100*y+z
            rows=[r for r in base if int(r['year'])==y and int(r['seed'])==(z+4 if y==2023 else seed)]
            assert len(rows)==45
            c=np.random.default_rng(seed).choice(np.array([500,1250,2500,4000])*S,size=(10,400)).T
            l=np.minimum(t,c)
            u=np.where(t>c,H,t)
            ids={'cheap':set(),'rr':set(),'all':set(np.flatnonzero((l<u).ravel()))}
            for ix,((i,j),r) in enumerate(zip(pairs,rows)):
                assert names[top[i]]==r['A'] and names[top[j]]==r['B'] and truth[ix]==r['truth']
                for arm in ('cheap','rr'):
                    seq=order(l[:,[i,j]],u[:,[i,j]],arm,0)[:int(r[arm])]
                    ids[arm].update((a//2)*10+(i,j)[a%2] for a in seq)
            entry=dict(year=y,seed=seed)
            for arm,keys in ids.items():
                b=int(l.ravel()[list(keys)].sum())/S
                r=int(t.ravel()[list(keys)].sum())/S
                for k,v in zip(('count','cap','restart','resume'),(len(keys),b,r,r-b)):
                    entry[arm+'_'+k]=v
                if arm!='all':
                    costs=[sum(float(row[arm+suffix]) for row in rows) for suffix in ('','_bill','_time')]
                    for k,v in zip(('count','cap','restart','resume'),costs+[costs[2]-costs[1]]):
                        entry['separate_'+arm+'_'+k]=round(v,6)
            cache.append(entry)
            if y==2023:
                ref=read(src/'shared.csv')[z]
                assert all(entry[k+'_cap']==float(ref[k]) for k in ('cheap','rr'))
            for arm in arms:
                progress.extend(dict(year=y,seed=seed,**r) for r in policy(t,c,arm,truth))
        for pre in ['','separate_']:
            for metric in ['count','cap','restart','resume']:
                x=[r for r in cache if r['year']==y]
                a,b=[np.array([r[pre+s+'_'+metric] for r in x]) for s in ['cheap','rr']]
                mid,lo,hi=ci(100*(1-a/b))
                effects.append(dict(year=y,payment='separate' if pre else 'cached',metric=metric,
                              cheap=a.mean(),rr=b.mean(),mean_pct=mid,lo=lo,hi=hi))
        print('shared',y,flush=True)
    save(out,'cache',cache)
    save(out,'progress',progress)
    save(out,'effects',effects)

if __name__=='__main__':
    shared(Path(sys.argv[1]))
