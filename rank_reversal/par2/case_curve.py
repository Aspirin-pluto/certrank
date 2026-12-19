"""Hold q at its negative peak in the most improved two-direction pair."""
import csv,os,tempfile,subprocess
from pathlib import Path
import par2_exact as ex
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def main():
    with (ROOT/'par2/results/pairs.csv').open() as fh:
        rows=[r for r in csv.DictReader(fh) if r['initial_signs']=='0']
    r=max(rows,key=lambda x:int(x['saving']))
    key=tuple(int(r[k]) for k in ('year','i','j'))
    assert key==(2021,38,42)
    z=next(z for z in ex.eligible(ROOT) if z[:3]==key)
    l,u,t,ind,(x,h,fx),(y,g,fy)=ex.prepare(z)
    assert tuple(g[fy])==(4888570000,1)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        lib=str(Path(tmp)/'search.so')
        subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-shared','-fPIC',str(ROOT/'par2/par2_search.cpp'),'-o',lib],check=True)
        ex.init(lib)
        for j in range(len(x)):
            best,ids,_=ex.solve(x[j:j+1],y[fy:fy+1],-1)
            chosen=np.ones(len(ind),dtype=bool); chosen[ids]=False
            ex.replay(l,u,t,h[j],g[fy],ind[chosen].tolist(),1)
            rows.append([int(h[j,0]),int(h[j,1]),int(x[j,0])+400*ex.S+1,len(ind)-best])
    assert min(a[-1] for a in rows)==307 and rows[fx][-1]==462
    assert (ind%2==0).sum()==237
    assert [(x[j,1:][ind%2==0]>0).sum() for j in (fx,0)]==[213,12]
    assert rows[0]==[90129000,0,457849630,307] and rows[fx]==[2259230000,1,12384169030,462]
    with (ROOT/'results/case_curve.csv').open('w',newline='') as f:
        csv.writer(f).writerows([['event_us','left','full_sum_us','joint_cost']]+rows)
    print(r['A'],r['B'],len(rows),'eligible positive sites. Maximum lead',rows[fx], 'minimum cost',min(rows,key=lambda z:z[3]))
if __name__=='__main__':main()
