"""Compute margin bands where a count is optimal. Does not use reference optima."""
from profiles import ROOT,S,H,cases
from domain import Domain
import sys,csv,os,ctypes as ct,tempfile,subprocess,argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from collections import Counter
sys.path.insert(0,str(ROOT/'par2'))
import check_witnesses

def init(path):
    global lib
    lib=ct.CDLL(str(path)).frontier
    i,t=ct.c_int,ct.c_int64
    a=np.ctypeslib.ndpointer(dtype=np.int64,flags="C_CONTIGUOUS")
    lib.argtypes=[i,a,i,a,t,t,t,a,a,ct.c_char_p]
    lib.restype=None

def band(job):
    key,names,cols,c=job
    d=Domain(cols)
    F=max(d.signs(c))
    if F>=d.R:return [],[]
    check_witnesses.C=c
    r=sorted(((t,int(l),abs(v),int(v<0)) for (t,l),v in check_witnesses.sweep(*cols).items() if abs(v)>F),key=lambda x:(x[0],-x[1]))
    sites=np.array(r,dtype=np.int64)
    vals=np.array([(t,k) for k,col in enumerate(cols) for t in col if c<t<=H],dtype=np.int64)
    m=len(vals)
    out=np.zeros((m+1,11),dtype=np.int64)
    ops=np.zeros(2,dtype=np.int64)
    if key[0] in (2025,2026,20260):
        with tempfile.TemporaryDirectory() as tmp:
            zpath=os.fsencode(Path(tmp)/'remaining')
            lib(m,vals,len(r),sites,c+1,H,F,out,ops,zpath)
            candidates=np.fromfile(zpath,dtype=np.int64).reshape(-1,10)
        from capacity import exact
        optimum=exact(out,r,cols,c,F,candidates)
    else:
        lib(m,vals,len(r),sites,c+1,H,F,out,ops,None)
        optimum=None
    assert out[0,0]==d.R
    rows=[];caps=[]
    lower=F
    for h in range(m,-1,-1):
        top,ex,sp,ov,one,sp2,l,r0,e,i,j=map(int,out[h])
        if optimum is not None:
            assert top>=max(F,ov)>=optimum[h]>=max(F,one,sp) and (h==0 or optimum[h-1]>=max(ov,F))
            if top>F:
                caps.append((*key,c//S,len(cols[0]),m,h,F,top,max(F,ov),optimum[h]))
        if top==lower:continue
        assert top>lower and sp2==sp and top>=ov>=sp>=ex and ov>=one>=ex
        row=(*key,c//S,len(cols[0]),m,h,lower,top,max(lower,ex),max(lower,sp),max(lower,ov),max(lower,one))
        row+=(max(lower,int(optimum[h])) if optimum is not None else -1,)
        if sp>lower:
            p,pl,_,s=r[l];q,ql,_,_=r[r0]
            row+=s,p,pl,q,ql,e,i,j
        else:row+=(-1,)*8
        rows.append(row);lower=top
    assert lower==d.R
    return rows,caps

fields='year i j c n m h low high extreme spacing overlap single exact first p lp q lq e na nb'.split()
def run(years,cs,jobs,path):
    with tempfile.TemporaryDirectory() as tmp, path.with_name('caps.csv').open('w',newline='') as ck:
        full=csv.writer(ck)
        full.writerow('year i j c n m h F count overlap exact'.split())
        so=Path(tmp)/'frontier.so'
        subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-fPIC','-shared',str(Path(__file__).with_name('frontier.cpp')),'-o',str(so)],check=True)
        with ProcessPoolExecutor(jobs,initializer=init,initargs=(so,)) as pool, path.open('w',newline='') as f:
            w=csv.writer(f);w.writerow(fields)
            for year in years:
                inp=[(*t,c*S) for t in cases([year]) for c in cs]
                size=Counter();length=Counter()
                for rows,caps in pool.map(band,inp,chunksize=2):
                    full.writerows(caps)
                    if not rows:continue
                    w.writerows(rows);size['pairs']+=1
                    for row in rows:
                        d=dict(zip(fields,row))
                        for k in ['high','extreme','spacing','overlap','single']:
                            size[k]+=int(d[k]==d['high']);length[k]+=d[k]-d['low']
                print(year,dict(size),dict(length),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--years',type=int,nargs='+',default=[2021,2022,2023,2024,2025,2026,20260])
    a.add_argument('--checkpoints',type=int,nargs='+',default=[60,300])
    a.add_argument('--workers',type=int,default=4)
    a.add_argument('--out',type=Path,default=ROOT/'results/bands.csv')
    z=a.parse_args();run(z.years,z.checkpoints,z.workers,z.out)
