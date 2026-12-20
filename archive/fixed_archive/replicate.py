"""Portable replay and measurement entry point. Only scratch/ is written on new runs."""
import argparse,os,sys,subprocess,zipfile,hashlib,json,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments'))
os.environ.update(PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
sys.dont_write_bytecode=True
BASE=ROOT/'results/live'
def call(name,*args):
    cmd=[sys.executable,'-u',str(ROOT/'experiments'/(name+'.py')),*map(str,args)]
    print('Running',name,*args,flush=True)
    subprocess.run(cmd,check=True,cwd=ROOT)
def pack(dest):
    zipname=dest.with_suffix('.zip')
    sha=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
    sums={str(x.relative_to(dest).as_posix()):sha(x) for x in sorted(dest.rglob('*')) if x.is_file() and x.suffix in ('.json','.csv')}
    with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED) as z:
        for n in sums:z.write(dest/n,n)
        z.writestr('SHA256SUMS.txt',''.join(f'{h}  {n}\n' for n,h in sums.items()))
    with zipfile.ZipFile(zipname) as z:assert z.testzip() is None
    print('Local results',zipname,sha(zipname),flush=True)
def check(full):
    import analyse_live,analyse_hold,external,online_opt,competition
    from audit import read
    from live import sha
    with tempfile.TemporaryDirectory() as tmp:
        for name in ['extended','public','external','hold','competition']:
            src=BASE/name
            d=Path(tmp)/name;d.mkdir()
            if name=='external':external.audit(d)
            elif name in ('hold','competition'):
                if name=='competition':competition.configure()
                analyse_hold.summarise(src,d)
                online_opt.check(src,d,full)
            else:analyse_live.analyze(src,d)
            for p in d.glob('*.csv'):
                assert read(p)==read(src/p.name),p.name
            print(name,'Verified',len(list(d.glob('*.csv'))),'tables')
    for p,h in json.loads((ROOT/'live_sha256.json').read_text()).items():assert sha(ROOT/p)==h,p
    print('Live checks passed')
def main():
    if not __debug__:raise RuntimeError('Disable optimisation')
    p=argparse.ArgumentParser()
    p.add_argument('task',choices=['verify','verify-native','smoke','extended','public','hold','competition','timing','all'])
    p.add_argument('--host',default='pc2')
    p.add_argument('--jobs',type=int,default=4)
    a=p.parse_args()
    if a.task.startswith('verify'):return check(a.task=='verify-native')
    if not a.host.replace('-','').replace('_','').isalnum() or a.host=='m1':p.error('Choose a new host alias')
    todo={'all':['competition','hold','public','extended'],'timing':['public','extended']}.get(a.task,[a.task])
    if {'competition','hold'}&set(todo) and os.name!='posix':p.error('Use WSL2, macOS or Linux for the paused arms. Use timing on native Windows.')
    dest=ROOT/'scratch'/('live_'+a.host+('_smoke' if a.task=='smoke' else ''))
    dest.mkdir(parents=True,exist_ok=True)
    for profile in todo:
        d=dest/profile
        if profile in ('smoke','extended','public'):
            call('live',profile,'--host',a.host,'--out',d,'--jobs',1 if profile=='public' else a.jobs)
            call('analyse_live',d,d)
        else:
            call(profile,'--host',a.host,'--out',d)
            if profile=='hold':call('analyse_hold',d,d)
            call('online_opt',d)
        pack(dest)
    if a.task!='smoke':
        call('compare_hosts',BASE,dest,dest/'comparison')
        pack(dest)
if __name__=='__main__':main()
