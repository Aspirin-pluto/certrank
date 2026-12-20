"""Fresh random 3-SAT, true process time with a kill limit. No writes to data/."""
import csv, time, platform, subprocess, sys, json, tempfile, random, hashlib, argparse
from pathlib import Path
from datetime import datetime,timezone
import pycosat
ROOT=Path(__file__).resolve().parents[1]
def run(n,seed,limit):
    rng=random.Random(seed)
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/'formula.cnf'
        result=src.with_suffix('.json')
        m=round(4.267*n)
        with src.open('w',newline='\n') as f:
            print('p cnf',n,m,file=f)
            for _ in range(m):
                print(*[v if rng.random()<.5 else -v for v in rng.sample(range(1,n+1),3)],0,file=f)
        begin=datetime.now(timezone.utc).isoformat()
        start=time.perf_counter()
        try:
            subprocess.run([sys.executable,str(ROOT/'experiments/_solve_worker.py'),str(src),str(result)],check=True,timeout=limit)
            wall=time.perf_counter()-start
            obj=json.loads(result.read_text())
            status='SAT' if obj['status'].startswith('[') else obj['status']
            assert status in ('SAT','UNSAT')
            dt=obj['dt']
        except subprocess.TimeoutExpired:
            wall=time.perf_counter()-start
            status,dt='timeout',''
        return dict(seed=seed,n=n,m=m,limit=limit,utc=begin,sha256=hashlib.sha256(src.read_bytes()).hexdigest(),status=status,wall=wall,solve=dt)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--smoke',action='store_true')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    print(platform.platform(),platform.processor(),sys.version,pycosat.__version__,sys.argv,flush=True)
    schedule=[(120,30100,3)] if a.smoke else [(n,30100+i,120) for i,n in enumerate([320,340,360,380,400,420]*2)]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    done=set()
    if a.out.exists():
        with a.out.open() as f:done={(int(r['n']),int(r['seed'])) for r in csv.DictReader(f)}
    with a.out.open('a',newline='') as f:
        for n,s,l in schedule:
            if (n,s) in done: continue
            row=run(n,s,l)
            wr=csv.DictWriter(f,fieldnames=row)
            if not f.tell():wr.writeheader()
            wr.writerow(row);f.flush();print(row,flush=True)
