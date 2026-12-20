"""Paired resolution study with a separate spawned process for every solver call."""
from joint import *
import multiprocessing as mp,psutil,resource

def worker(ch,case,method):
    if method=='bb':native()
    ch.send('ready')
    ch.recv()
    start=time.perf_counter()
    if method=='dp':
        k,status=exact_reversal(*case),'exact'
    else:
        res=solve(*case,ms=3600000)
        k,status=res['optimum'],res['status']
    elapsed=time.perf_counter()-start
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1024**(2 if sys.platform=='darwin' else 1))
    ch.send((k,status,elapsed,rss))
    ch.close()

def trial(case,method,seconds,memory):
    ctx=mp.get_context('spawn')
    a,b=ctx.Pipe()
    child=ctx.Process(target=worker,args=(b,case,method))
    child.start()
    b.close()
    try:
        assert a.poll(60) and a.recv()=='ready'
        proc=psutil.Process(child.pid)
        start=time.perf_counter()
        a.send(1)
        peak=0
        while not a.poll(.005):
            peak=max(peak,proc.memory_info().rss/2**20)
            elapsed=time.perf_counter()-start
            if elapsed>=seconds or peak>=memory:
                return '',('memory' if peak>=memory else 'timeout'),elapsed,peak
        return a.recv()
    finally:
        child.join(.04)
        if child.is_alive():child.kill();child.join()
        a.close()

def cases(reps):
    for n in [6,8,12,16,32,80,400]:
        for y in FILES:
            names,_,_=panel(y,n)
            found=0
            for i,j in combinations(range(len(names)),2):
                l,u,t=inputs(y,n,i,j)
                _,L,U=bands(l,u,30*S,H)
                if certify_ticks(t,t,30*S,H)=='R' and L.max()<=0 and U.min()>=0:
                    yield y,n,i,j
                    found+=1
                    if found>=reps:break
            if found<reps:print('Candidates exhausted',y,n,found,flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--seconds',type=float,default=2.)
    p.add_argument('--memory',type=int,default=320)
    p.add_argument('--reps',type=int,default=1)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    dest=a.out/'scale.csv'
    if dest.exists():
        old=read(dest)
        assert all(float(r['limit_s'])==a.seconds and int(r['limit_MiB'])==a.memory for r in old)
    else:old=[]
    done={r['id']:r['opt'] for r in old}
    native()
    with dest.open('a',newline='') as f:
        w=None
        for y,n,i,j in cases(a.reps):
            for scale in (1,1000,S):
                l,u,t=inputs(y,n,i,j,scale=scale)
                case=l,u,t,30*scale,5000*scale,0
                m=int((l<u).sum())
                truth=certify_ticks(t,t,*case[3:])
                opt=[]
                for method in ('bb','dp'):
                    key=f'{y}-{n}-{i}-{j}-{scale}-{method}'
                    if key in done:
                        if done[key]:opt.append(int(done[key]))
                        continue
                    k,status,elapsed,peak=trial(case,method,a.seconds,a.memory) if truth=='R' else ('','changed',0,0)
                    if k!='':opt.append(k)
                    row=dict(id=key,year=y,n=n,i=i,j=j,m=m,scale=scale,truth=truth,method=method,
                             limit_s=a.seconds,limit_MiB=a.memory,opt=k,status=status,seconds=elapsed,peak_MiB=peak)
                    if w is None:
                        w=csv.DictWriter(f,fieldnames=list(row))
                        if not dest.stat().st_size:w.writeheader()
                    w.writerow(row);f.flush()
                assert len(set(opt))<=1
                if m<=12 and opt:assert brute_reversal(*case)==opt[0]
            print(y,n,i,j,'checked',flush=True)
if __name__=='__main__':main()
