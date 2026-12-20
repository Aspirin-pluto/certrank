"""Exact cardinality branch and bound on released capped times."""
from audit import *
import ctypes as ct, tempfile, subprocess,os
from functools import lru_cache
from certrank.ticks import gains,validate

@lru_cache(None)
def native():
    with tempfile.TemporaryDirectory() as d:
        target=Path(d)/'joint.so'
        subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-shared','-fPIC',
                        str(Path(__file__).with_suffix('.cpp')),'-o',str(target)],check=True)
        fn=ct.CDLL(str(target)).solve
        arr=np.ctypeslib.ndpointer(dtype=np.int64,flags='C_CONTIGUOUS')
        fn.argtypes=[ct.c_int]*3+[arr]*6+[ct.c_int,arr,arr,ct.c_int]
        fn.restype=ct.c_int
        return fn

def solve(l,u,t,a,H,e,ms=1000):
    validate(l,u,a,H,e,t)
    assert len(t)<=400 and H<=5000*10**6 and 0<ms<2**31
    f,L,U,X,Y,ids=gains(l,u,t,a,H)
    def side(b,g):
        truth=b+g.sum(1)
        assert truth.max()>e
        # A later budget cannot be better unless the true signed margin grows.
        take=(truth>e)&(truth>np.r_[-2**60,np.maximum.accumulate(truth)[:-1]])
        g=g[take]
        r=np.maximum(0,int(e)+1-b[take])
        order=np.argsort(-g,axis=1,kind='stable')
        k=(np.take_along_axis(g,order,1).cumsum(1)<r[:,None]).sum(1)+(r>0)
        i=k.argmin()
        return g,r,k,set(order[i,:k[i]])
    x,r,ka,p=side(L,X)
    y,s,kb,q=side(-U,Y)
    baseline=p|q
    z=np.array(sorted(baseline),dtype=np.int64)
    calls=np.array([0,0,1],dtype=np.int64)
    b=max(len(p),len(q))
    if b<len(z):
        size=native()(len(ids),len(r),len(s),x,y,r,s,ka,kb,len(z),z,calls,ms)
        z=z[:size]
    cert=sorted(map(int,ids[z]))
    assert len(set(cert))==len(cert) and b<=len(cert)<=len(baseline)<=2*len(cert)
    assert certify_ticks(*reveal(l,u,t,cert),a,H,e)=='R'
    return dict(kL=len(p),kU=len(q),union=len(baseline),lower=b,upper=len(cert),
                optimum=len(cert) if calls[2] else '',status='exact' if calls[2] else 'timeout',
                pairs=calls[0],calls=calls[1],witness=' '.join(map(str,cert)))

@lru_cache(None)
def panel(y,n,seed=0,mode='mixed'):
    _,names,W=load(y)
    t=np.minimum(W if n==400 else W[np.random.default_rng(0).choice(400,n,False)],H)
    tiers=TIERS if mode=='mixed' else np.array([60,600,1250,3600])*S
    c=np.random.default_rng(y+10000*seed).choice(tiers,size=t.shape)
    return names,t,c

def inputs(y,n,i,j,seed=0,scale=S,mode='mixed'):
    names,t,c=panel(y,n,seed,mode)
    unit=S//scale
    truth=np.ascontiguousarray((t[:,[i,j]]+unit//2)//unit)
    l=np.minimum(truth,c[:,[i,j]]//unit)
    return l,np.where(l<truth,5000*scale,truth),truth

def experiment(out,n,seed,eps,ms,mode="mixed"):
    import resource
    out.mkdir(exist_ok=True,parents=True)
    path=out/(f'joint_{n}_{seed}_{eps}'+('_high' if mode=='high' else '')+'.csv')
    done={(int(r['year']),int(r['i']),int(r['j'])) for r in read(path)} if path.exists() else set()
    native()
    with path.open('a',newline='') as sink:
        writer=None
        for y in FILES:
            names,t,c=panel(y,n,seed)
            for i,j in combinations(range(len(names)),2):
                if (y,i,j) in done:continue
                l,u,t=inputs(y,n,i,j,seed,mode=mode)
                a,e=30*S,round(n*eps*S)
                if certify_ticks(t,t,a,H,e)!='R':continue
                start=time.perf_counter()
                result=solve(l,u,t,a,H,e,ms)
                seconds=time.perf_counter()-start
                peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1024**(2 if sys.platform=='darwin' else 1))
                row=dict(year=y,n=n,seed=seed,eps=eps,i=i,j=j,A=names[i],B=names[j],m=int((u>l).sum()),
                         seconds=seconds,process_peak_MiB=peak,limit_ms=ms,**result)
                if writer is None:
                    writer=csv.DictWriter(sink,fieldnames=list(row))
                    if not path.stat().st_size:writer.writeheader()
                writer.writerow(row);sink.flush()
            print(y,path,Counter(r['status'] for r in read(path)),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--n',type=int,default=400)
    p.add_argument('--seeds',type=int,default=1)
    p.add_argument('--eps',type=float,default=0.)
    p.add_argument('--ms',type=int,default=1000)
    p.add_argument('--mode',choices=['high','mixed'],default='mixed')
    args=p.parse_args()
    for seed in range(args.seeds):experiment(args.out,args.n,seed,args.eps,args.ms,args.mode)
