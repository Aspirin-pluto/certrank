"""Fresh SAT processes, preassigned disclosure times, parent-side live observations.
Run this file as a script. Each child has its own solver. Nothing in raw data is edited.
"""
import argparse,csv,hashlib,json,os,sys,time,platform,subprocess,random,itertools,threading
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from multiprocessing import get_context
import pysat,psutil
ROOT=Path(__file__).resolve().parents[1]
N=1000000000
SOLVERS=['cadical195','glucose4','minisat22']
SPECS={'extended':(120,10,5000,[25,250,1250,2500]),
       'public':(52,10,1000,[2,10,50,250]),'smoke':(4,4,100,[2,5,25,50])}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def stamp():return datetime.now(timezone.utc).isoformat(timespec='milliseconds')
def cpu():
    if sys.platform=='darwin':
        return subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'],text=True).strip()
    if sys.platform.startswith('linux'):
        for line in Path('/proc/cpuinfo').read_text().splitlines():
            if line.startswith('model name'):return line.split(':',1)[1].strip()
    return platform.processor() or platform.machine()
def config(kind,jobs,host):
    files,rounds,limit,tiers=SPECS[kind]
    d=ROOT/('live_inputs' if kind=='public' else 'data/r3sat120')
    paths=sorted(d.glob('*.cnf'))[:files]
    if len(paths)!=files:raise RuntimeError(f'Need {files} CNFs in {d}')
    return d,dict(profile=kind,host=host,workers=jobs,solvers=SOLVERS,rounds=rounds,limit_ms=limit,tiers_ms=tiers,
        cap_seed=74019,shuffle_seed=27185,sha256={x.name:sha(x) for x in paths},params='native defaults, fresh process',
        pysat=pysat.__version__,python=platform.python_version(),os=platform.platform(),cpu=cpu(),threads=psutil.cpu_count(),
        memory_GiB=round(psutil.virtual_memory().total/2**30,1),driver=sha(Path(__file__)))
def schedule(cfg):
    base=list(itertools.product(sorted(cfg['sha256']),cfg['solvers']))
    rng=random.Random(cfg['cap_seed'])
    caps={(f,s):rng.choice(cfg['tiers_ms']) for f,s in base}
    for rep in range(cfg['rounds']):
        jobs=base.copy()
        random.Random(cfg['shuffle_seed']+rep).shuffle(jobs)
        for pos,(name,solver) in enumerate(jobs):
            yield dict(rep=rep,position=pos,file=name,solver=solver,cap_ms=caps[name,solver])
def child(conn,path,name):
    from pysat.formula import CNF
    from pysat.solvers import Solver
    with Solver(name=name,bootstrap_with=CNF(from_file=str(path)).clauses) as s:
        conn.send('ready');conn.recv()
        start=time.perf_counter_ns()
        conn.send(start)
        cpu0=time.process_time_ns()
        ans=s.solve()
        end=time.perf_counter_ns()
        cputime=time.process_time_ns()-cpu0
        stats=s.accum_stats()
        conn.send(('SAT' if ans else 'UNSAT',end-start,cputime,stats.get('conflicts'),stats.get('decisions')))
def measure(d,cfg,row):
    ctx=get_context('spawn')
    a,b=ctx.Pipe()
    proc=ctx.Process(target=child,args=(b,d/row['file'],row['solver']))
    h=cfg['limit_ms']*1000000
    c=row['cap_ms']*1000000
    start_utc=stamp()
    clock=time.perf_counter_ns
    t=clock()
    proc.start();b.close()
    try:
        if not a.poll(45) or a.recv()!='ready':raise RuntimeError('failed solver startup')
        a.send(1)
        if not a.poll(10):raise RuntimeError('solver did not start')
        launch=a.recv()
        def wait_to(offset):
            return a.poll(max(0.,(launch+offset-clock())/N))
        ready=wait_to(c)
        seen=clock()-launch
        if not ready and seen<c:
            ready=wait_to(c);seen=clock()-launch
        event='reply' if ready else 'pending'
        if ready or wait_to(h):
            status,elapsed,cpu_ns,conf,decisions=a.recv()
            final=clock()-launch
            if elapsed>h:status='LIMIT'
        else:
            final=clock()-launch
            status,elapsed,cpu_ns,conf,decisions='LIMIT',h,'','',''
        ns=min(elapsed,h)
    finally:
        if proc.is_alive() and not a.poll(.002):proc.terminate()
        proc.join(2)
        if proc.is_alive():proc.kill();proc.join()
        a.close()
    return dict(**row,started_utc=start_utc,pid=proc.pid,live_event=event,seen_ns=seen,status=status,
        ns=ns,raw_reply_ns=elapsed if cpu_ns!='' else '',cpu_ns=cpu_ns,conflicts=conf,decisions=decisions,
        final_seen_ns=final,process_ns=clock()-t)
def run(kind,jobs,host,out):
    if jobs<1 or jobs>16:raise ValueError('Use 1 to 16 workers')
    d,cfg=config(kind,jobs,host)
    out.mkdir(parents=True,exist_ok=True)
    meta=out/'host.json'
    if meta.exists():
        if json.loads(meta.read_text())!=cfg:raise RuntimeError('Configuration mismatch. Use a fresh folder.')
    else:meta.write_text(json.dumps(cfg,indent=2)+'\n')
    work=list(schedule(cfg))
    keys={(r['rep'],r['position']):r for r in work}
    old=set()
    path=out/'runs.csv'
    if path.exists():
        with path.open(newline='') as f:
            for r in csv.DictReader(f):
                k=(int(r['rep']),int(r['position']))
                if k in old or any(str(v)!=r[l] for l,v in keys[k].items()) or not int(r['process_ns']):
                    raise ValueError('Invalid saved result')
                old.add(k)
    print(stamp(),cfg['cpu'],kind,'workers',jobs,'completed',len(old),'of',len(work),flush=True)
    with path.open('a',newline='') as f, ThreadPoolExecutor(max_workers=jobs) as pool:
        w=None
        for rep in range(cfg['rounds']):
            pending=[r for r in work if r['rep']==rep and (rep,r['position']) not in old]
            futures=[]
            try:
                for r in pending:futures.append(pool.submit(measure,d,cfg,r))
                for future in as_completed(futures):
                    r=future.result()
                    if w is None:
                        w=csv.DictWriter(f,fieldnames=list(r))
                        if not path.stat().st_size:w.writeheader()
                    w.writerow(r);f.flush()
                    old.add((rep,r['position']))
                    if len(old)%60==0:print(stamp(),len(old),'/',len(work),flush=True)
            finally:
                for job in futures:job.cancel()
    if len(old)!=len(work):raise RuntimeError('Incomplete')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('profile',choices=SPECS)
    p.add_argument('--host',required=True)
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.profile,a.jobs,a.host,a.out)
