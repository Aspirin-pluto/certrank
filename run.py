"""Run from anywhere. Each fresh measurement profile writes only to scratch/."""
from pathlib import Path
import subprocess,sys,os,argparse
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
def run(file,*args):
    cmd=[sys.executable,'experiments/'+file+'.py',*map(str,args)]
    print('>',*cmd,flush=True)
    subprocess.run(cmd,check=True)
def main():
    if not __debug__:raise RuntimeError('Disable Python optimisation.')
    p=argparse.ArgumentParser()
    p.add_argument('profile',choices=['verify','full','bounds','smoke','repeat','extend','scale','masks','stress'])
    p.add_argument('--name',default='local',help='output subdirectory under scratch')
    a=p.parse_args()
    if not a.name.replace('_','').replace('-','').isalnum():p.error('Use letters, digits, underscores and hyphens.')
    mode=a.profile
    folder=Path('scratch')/(a.name+'_'+mode)
    if mode in ('verify','full'):
        opts=['--full'] if mode=='full' else []
        run('reproduce',*opts)
        run('verify_long',*opts)
        run('report','results/long')
        subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-q'],cwd='code',check=True)
        subprocess.run([sys.executable, 'archive/fixed_archive/tools/static_check.py'], check=True)
        subprocess.run([sys.executable, 'sat2027/check.py'], check=True)
        subprocess.run([sys.executable, '-B', 'rank_reversal/demo.py'], check=True)
    elif mode in ('smoke','repeat','extend'):
        n,passes,limit={'smoke':(4,4,.1),'repeat':(60,8,1),'extend':(120,10,5)}[mode]
        more=['--solvers','cadical195','glucose4','minisat22'] if mode=='extend' else []
        run('repeat','--out',folder/'host','--n',n,'--rounds',passes,'--limit',limit,*more)
        run('timing_analysis',folder/'host',folder)
    elif mode=='bounds':
        run('shared_bounds','--out',folder)
    elif mode=='scale':
        run('scale','--out',folder)
    elif mode=='stress':
        run('scale','--out',folder,'--reps',5,'--seconds',15,'--memory',768)
    else:
        for args in [['--seeds',5],['--mode','high'],['--eps',.5],['--eps',.5,'--mode','high'],['--n',80]]:
            run('joint','--out',folder,'--ms',2000,*args)
        run('census',folder)
        run('shared_policy',folder)
    print('Finished',mode,folder if mode not in ['verify','full'] else '',flush=True)
if __name__=='__main__':main()
