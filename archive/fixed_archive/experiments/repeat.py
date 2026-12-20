"""Single-host repeated SAT measurements. Fresh solver process, parent wall watchdog."""
import argparse,platform,hashlib,sys,random,time,json,csv,itertools
from pathlib import Path
from multiprocessing import get_context
import pysat

def worker(ch,path,name):
    from pysat.formula import CNF
    from pysat.solvers import Solver
    with Solver(name=name,bootstrap_with=CNF(from_file=str(path)).clauses) as s:
        ch.send('ready')
        ch.recv()
        t=time.perf_counter_ns()
        result=s.solve()
        elapsed=time.perf_counter_ns()-t
        ch.send(('SAT' if result else 'UNSAT',elapsed,s.accum_stats()['conflicts']))

def measure(path,name,limit):
    ctx=get_context('spawn')
    a,b=ctx.Pipe()
    p=ctx.Process(target=worker,args=(b,path,name))
    t=time.perf_counter_ns()
    p.start()
    b.close()
    try:
        if not a.poll(60) or a.recv()!='ready':raise RuntimeError('Startup failure')
        a.send(1)
        if a.poll(limit):
            status,ns,conflicts=a.recv()
        else:
            status,ns,conflicts='LIMIT',int(limit*1e9),''
        if status=='LIMIT' or ns>limit*1e9:
            status,ns,conflicts='LIMIT',int(limit*1e9),''
    finally:
        if p.is_alive() and not a.poll(0.004):p.terminate()
        p.join(3)
        if p.is_alive():p.kill();p.join()
        a.close()
    return status,ns,conflicts,time.perf_counter_ns()-t

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--cnf',type=Path,default=Path(__file__).resolve().parents[1]/'data/r3sat120')
    parser.add_argument('--n',type=int,default=60)
    parser.add_argument('--rounds',type=int,default=8)
    parser.add_argument('--limit',type=float,default=1.)
    parser.add_argument('--solvers',nargs='+',default=['cadical195','glucose4'])
    args=parser.parse_args()
    assert args.rounds>=4 and args.limit>0 and args.n>=4 and len(set(args.solvers))==len(args.solvers)>=2
    files=sorted(args.cnf.glob('*.cnf'))[:args.n]
    assert len(files)==args.n
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    args.out.mkdir(parents=True,exist_ok=True)
    cfg=dict(sha256=hashes,solvers=args.solvers,params='native defaults, fresh process',pysat=pysat.__version__,
             python=platform.python_version(),system=platform.platform(),limit=args.limit,rounds=args.rounds,order_seed=27185)
    meta=args.out/'host.json'
    if meta.exists() and json.loads(meta.read_text())!=cfg:raise ValueError('Configuration changed. Choose another directory.')
    meta.write_text(json.dumps(cfg,indent=2)+'\n')
    fn=args.out/'runs.csv'
    cols='rep position file solver status ns conflicts process_ns'.split()
    old=set()
    if fn.exists():
        with fn.open(newline='') as f:
            for r in csv.DictReader(f):
                assert int(r['process_ns'])>0
                old.add((int(r['rep']),r['file'],r['solver']))
    with fn.open('a',newline='') as f:
        w=csv.writer(f)
        if not fn.stat().st_size:w.writerow(cols)
        for rep in range(args.rounds):
            jobs=list(itertools.product(files,args.solvers))
            random.Random(cfg['order_seed']+rep).shuffle(jobs)
            for j,(path,name) in enumerate(jobs):
                if (rep,path.name,name) in old:continue
                w.writerow([rep,j,path.name,name,*measure(path,name,args.limit)])
                f.flush()
            print('Completed pass',rep+1,flush=True)
if __name__=='__main__':main()
