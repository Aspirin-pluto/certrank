"""Fixed-list-size comparison for the 60 joint Horizon pairs and preset deadlines."""
import ctypes as ct, tempfile, csv, os, subprocess
from pathlib import Path
from random import Random
from collections import Counter
import numpy as np
from profiles import H,S,ROOT, load
import anchored,fold,min_total_dev
from exchange_layers import run

def engine(tmp):
    src=Path(__file__).with_suffix('.cpp')
    so=Path(tmp)/'block_score.so'
    subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-fPIC','-shared',str(src),'-o',str(so)],check=True)
    f=ct.CDLL(str(so)).blocks
    t,i,v=ct.c_int64,ct.c_int,np.ctypeslib.ndpointer(dtype=np.int64,flags='C_CONTIGUOUS')
    f.restype=t
    f.argtypes=[t,t,i,v,i,v,i,v,i,t,v]
    return f

def score(f,a,b,sites,h,last,test=False):
    def value(c,s,i,v,j):
        p,l,A=c
        ax=sum(2*p-t for t in a[s:s+i] if t<=p-l)
        bx=sum((t if t<=p-l else 2*p)-ell for t in b[v:v+j])
        ay=sum(t-ell for t in a[s:s+i])
        by=sum(H-t for t in b[v:v+j])
        return min(A-ax-bx,last-ay-by)
    win=np.zeros(5,dtype=np.int64)
    arr=lambda v:np.asarray(v,dtype=np.int64)
    z=f(ell,H,len(a),arr(a),len(b),arr(b),len(sites),arr(sites),h,last,win)
    k,s,i,v,j=map(int,win)
    assert i+j==h and z==value(sites[k],s,i,v,j)
    if test:
        assert z==max(value(c,S0,r,V,h-r) for c in sites for r in range(h+1)
                      for S0 in range(len(a)-r+1) for V in range(len(b)-(h-r)+1))
    return z,(*sites[k][:2],s,i,v,j)

ell=60*S+1
def main():
    d=ROOT/'audit'
    with tempfile.TemporaryDirectory() as tmp:
        f=engine(tmp)
        rng=Random(3801)
        for _ in range(1000):
            a,b=[sorted(rng.choices([ell,77*S,91*S,300*S,2100*S,H],k=rng.randrange(8))) for i in range(2)]
            sites=[(rng.choice([91*S,300*S,2500*S]),rng.randrange(2),rng.randrange(1,H*3)) for i in range(3)]
            score(f,a,b,sites,rng.randrange(len(a)+len(b)+1),rng.randrange(1,H*3),True)
        print('PASS direct pair-of-block enumeration on 1000 small inputs')
        def rows(name):
            with (ROOT/'results'/(name+'.csv')).open() as r:return [{k:int(v) for k,v in z.items()} for z in csv.DictReader(r)]
        outcomes=[]
        archive={yr:load(yr)[2] for yr in (2025,2026)}
        fold.build(tmp); search=min_total_dev.build(tmp)
        for row in rows('horizon_budget')+[r for r in rows('preset') if r['exact']>0]:
            year,i,j,p,m=(row.get(k,0) for k in ('year','i','j','p_s','m'))
            w=archive[year]
            cols=[w[:,row[k]].tolist() for k in ('A','B')]
            a,b=[sorted(t for t in col if ell<=t<=H) for col in cols]
            assert len(a)+len(b)==m
            B=sum(cols[0])-sum(cols[1])
            if p:
                sites=[(p*S,0,abs(row['gap_p_us']))]
                h=m-row['tails']
                ref=row['exact']==row['tails']
                tab,br,_=fold.scan_pair(cols,[(*sites[0],0),(H,0,B,1)],ell,H,400*S,0)
                exact=run((tab[h][2],tab[h][1],br.get(h,[])),search)[0]
                base=row['block']
            else:
                sites=[z[:3] for z in anchored.domain(cols)[-1] if z[3]==0]
                h=m-row['K'];ref=row['budget_optimal']
                exact=row['exact'];base=row['block']
            best,certificate=score(f,a,b,sites,h,B)
            assert 400*S<best<=exact and (p or base<=best)
            outcomes.append(dict(year=year,i=i,j=j,preset_s=p,h=h,budget=m-h,tails_optimal=int(ref),
                both_blocks=best,exact=exact,diff=exact-best,**dict(zip('event left pos_A h_A pos_B h_B'.split(),certificate))))
    with (d/'block_score.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(outcomes[0]),lineterminator='\n');w.writeheader();w.writerows(outcomes)
    for p in (0,1000,2500):
        for joint in (None,1):
            group=[r for r in outcomes if r['preset_s']==p and (joint==None or r['tails_optimal'])]
            print('p',p,'tails optimal only',joint,'n',len(group),'strictly better',sum(r['diff']>0 for r in group),
                  'mean margin gain',sum(r['diff'] for r in group)/len(group)/400e6,
                  'max',max(r['diff'] for r in group)/400e6,
                  '2s flips',sum(r['both_blocks']<=800000000<r['exact'] for r in group))
if __name__=='__main__':main()
