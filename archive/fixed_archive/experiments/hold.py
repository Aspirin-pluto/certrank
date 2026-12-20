"""Online certificate acquisition in live, paused PySAT workers. POSIX only."""
from audit import *
from live import SOLVERS,sha,stamp,cpu
import tempfile,subprocess,struct,os,select,pysat
HERE=Path(__file__).resolve().parent
DIR=ROOT/'live_inputs'
NS=1000000
END=500*NS
START=20*NS
STAGES=[2,10,50,150]
clock=time.perf_counter_ns
def batches():
    panels=[]
    for family in ['ssa','uf175','uf225','uuf225']:
        files=sorted(f.name for f in DIR.glob(family+'*.cnf'))
        if len(files)!={'ssa':8,'uf175':24,'uf225':10,'uuf225':10}[family]:raise ValueError(family)
        step=8 if family=='uf175' else len(files)
        for pos in range(0,len(files),step):panels.append((family+str(pos//step),files[pos:pos+step]))
    return panels
def plan(rounds):
    for rep in range(rounds):
        cases=list(product(batches(),combinations(SOLVERS,2)))
        random.Random(80639+rep).shuffle(cases)
        for k,((panel,files),solvers) in enumerate(cases):
            rng=random.Random(84539+rep*100+k)
            items=[dict(index=i,file=f,solver=s,cap_ns=rng.choice(STAGES)*NS)
                    for i,(f,s) in enumerate(product(files,solvers))]
            order=list(range(len(items)));rng.shuffle(order)
            yield dict(id=f'r{rep:02d}b{k:02d}',panel=panel,rep=rep,items=items,order=order)
def signal(p):
    if not select.select([p.stdout],[],[],45)[0]:raise RuntimeError('Worker stalled')
    wire=p.stdout.read(9)
    if len(wire)!=9:raise RuntimeError('Worker failed '+str(p.poll()))
    label,time_ns=struct.unpack('=cq',wire)
    name={b'H':'LIMIT',b'S':'SAT',b'U':'UNSAT',b'P':'PAUSED'}[label]
    if label!=b'P' and p.wait(10)!=0:raise RuntimeError('Worker exit')
    return name,time_ns
def begin(dll,item,cut,children):
    start=clock()
    p=subprocess.Popen([sys.executable,str(HERE/'hold_worker.py'),str(dll),str(DIR/item['file']),item['solver'],str(cut),str(END)],
                       stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    children.append(p)
    name,ns=signal(p)
    return p,name,ns,clock()-start
def finish(p):
    t=clock()
    p.stdin.write(b'G');p.stdin.flush()
    name,ns=signal(p)
    return name,ns,clock()-t
def trial(dll,case):
    lo=np.zeros((len(case['items'])//2,2),np.int64)
    hi=lo.copy()
    records=[dict(v) for v in case['items']]
    handles={};children=[]
    try:
        start=clock()
        for i in case['order']:
            r=records[i]
            p,kind,ns,w=begin(dll,r,r['cap_ns'],children)
            r.update(pid=p.pid,initial=kind,first_ns=ns,launch_to_event_ns=w)
            lo.flat[i]=min(END,ns)
            if kind=='PAUSED':
                handles[i]=p;hi.flat[i]=END
                assert 0<ns<END
            else:
                hi.flat[i]=lo.flat[i]
                r.update(status=kind,total_ns=int(lo.flat[i]),end_raw_ns=ns)
        history=clock()-start
        t=clock()
        def certify():return certify_ticks(lo,hi,START,END,0)
        states=[certify()]
        seq=sorted(handles,key=lambda i:(records[i]['cap_ns'],i))
        bought=[]
        while states[-1]=='?' and len(bought)<len(seq):
            i=seq[len(bought)]
            kind,ns,w=finish(handles[i])
            assert lo.flat[i]<=min(END,ns)
            lo.flat[i]=hi.flat[i]=min(END,ns)
            bought.append(i)
            records[i].update(status=kind,total_ns=min(END,ns),end_raw_ns=ns,resume_wall_ns=w,phase='query')
            states.append(certify())
        decision=clock()-t
        # The policy can no longer inspect the following shadow outcomes.
        sealed=states[-1]
        for i in seq[len(bought):]:
            kind,ns,w=finish(handles[i])
            assert lo.flat[i]<=min(END,ns)
            lo.flat[i]=hi.flat[i]=min(END,ns)
            records[i].update(status=kind,total_ns=min(END,ns),end_raw_ns=ns,resume_wall_ns=w,phase='shadow')
        truth=certify()
        assert truth==sealed
        # Uninterrupted cold starts paired by formula and engine, in a new order.
        rng=random.Random(221+int(case['id'][1:3])*100+int(case['id'][-2:]))
        redo=seq.copy();rng.shuffle(redo)
        for i in redo:
            p,kind,ns,w=begin(dll,records[i],END,children)
            r=records[i]
            assert kind!='PAUSED' and (kind==r['status'] or 'LIMIT' in (kind,r['status']))
            r.update(restart_pid=p.pid,restart_status=kind,restart_ns=min(END,ns),restart_raw_ns=ns,restart_wall_ns=w)
        return dict(case=case['id'],opentime=history,decision_wall_ns=decision,states=states,
             resume_order=seq,restart_order=redo,queried=bought,truth=truth,records=records,ended=stamp())
    finally:
        for p in children:
            if p.poll() is None:p.kill();p.wait()
            p.stdin.close();p.stdout.close()
def atomic(path,what):
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(what,indent=2)+'\n')
    tmp.replace(path)
def collect(out,rounds,host,smoke):
    if os.name!='posix' or not __debug__:raise RuntimeError('Use Linux/WSL2/macOS with Python assertions enabled.')
    out.mkdir(exist_ok=True,parents=True)
    tasks=list(plan(rounds))
    if smoke:tasks=tasks[:2]
    cfg=dict(host=host,cpu=cpu(),os=platform.platform(),pysat=pysat.__version__,python=platform.python_version(),
             rounds=rounds,smoke=smoke,limit_ns=END,start_ns=START,tolerance_ns=0,tiers_ms=STAGES,
             hashes={p.name:sha(p) for p in DIR.glob('*.cnf')},
             sources={f:sha(HERE/f) for f in ['hold.py','hold_worker.py','hold.c']},schedule=tasks)
    manifest=out/'plan.json'
    if manifest.exists() and json.loads(manifest.read_text())!=cfg:raise ValueError('Use a different output folder')
    if not manifest.exists():atomic(manifest,cfg)
    with tempfile.TemporaryDirectory() as directory:
        dll=Path(directory)/'hold.so'
        subprocess.run([os.environ.get('CC','cc'),'-O2','-std=c11','-shared','-fPIC',str(HERE/'hold.c'),'-o',str(dll)],check=True)
        for j,case in enumerate(tasks):
            path=out/(case['id']+'.json')
            if path.exists():
                assert json.loads(path.read_text())['case']==case['id']
                continue
            x=trial(dll,case);atomic(path,x)
            print(stamp(),j+1,'/',len(tasks),case['id'],case['panel'],len(x['queried']),len(x['resume_order']),x['truth'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--rounds',type=int,default=5)
    p.add_argument('--host',required=True)
    p.add_argument('--smoke',action='store_true')
    args=p.parse_args()
    collect(args.out,args.rounds,args.host,args.smoke)
