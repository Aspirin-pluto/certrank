"""Compute Pareto-reduced counts and all exact PAR-2 thresholds from raw logs."""
from pathlib import Path
from bisect import bisect_right
from math import gcd
import tempfile,ctypes as ct, os,subprocess,csv,argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import numpy as np
from profiles import ROOT,S,H,cases
from after_split import inputs
from exchange_layers import exchanges,run
ELL=60*S+1

def build(tmp):
    src=Path(__file__).with_suffix('.cpp')
    so=Path(tmp)/'fold.so'
    subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-fPIC',
                    '-shared',str(src),'-o',str(so)],check=True)
    global scan
    scan=ct.CDLL(str(so)).solve_fold
    arr=np.ctypeslib.ndpointer(dtype=np.int64,flags='C_CONTIGUOUS')
    i,t=ct.c_int,ct.c_int64
    scan.argtypes=[i,arr,i,arr,t,t,t,i,arr,ct.c_char_p]
    scan.restype=None

def scan_pair(cols,sites,ell,horizon,floor,folded=1):
    vals=np.asarray([(v,k) for k,col in enumerate(cols)
                     for v in col if ell<=v<=horizon],dtype=np.int64)
    m=len(vals)
    out=np.zeros((m+1,9),dtype=np.int64)
    out[:,:4]=floor
    with tempfile.TemporaryDirectory() as tmp:
        file=os.fsencode(Path(tmp)/'splits.bin')
        scan(m,vals,len(sites),np.asarray(sites,dtype=np.int64),ell,horizon,floor,folded,out,file)
        pending=np.fromfile(file,dtype=np.int64).reshape(-1,12)
    late=[sorted(t for t in col if ell<=t<=horizon) for col in cols]
    branches={}
    probes=Counter()
    for entry in pending:
        h,I,ip,iq,k,j,zeros,ff,gg,mm,nn,lam=map(int,entry)
        p,left,_,s=sites[ip]
        at,bt=late[s],late[1-s]
        a=[2*p-t for t in reversed(at[:bisect_right(at,p-left)])]
        b=[t-ell for t in bt[:bisect_right(bt,p-left)]]
        dp=2*p-ell
        big=a+[dp]*zeros
        assert mm==sum(big[:k])+sum(b[:j]) and nn==sum(big[len(big)-k:])+sum(b[len(b)-j:])
        assert 2*mm<ff-gg<2*nn and I==(ff+gg)//2
        # Only now distinguish how many of the zero-y entries were chosen.
        # Fixing this count restores the original within-list time grid.
        for zero in range(max(0,k-len(a)),min(k,zeros)+1):
            probes[h]+=1
            i=k-zero
            f,g=ff-zero*dp,gg+zero*dp
            M=sum(a[:i])+sum(b[:j])
            N=sum(a[len(a)-i:])+sum(b[len(b)-j:])
            aa,bb=a,b
            ii,jj=i,j
            v=max(min(f-M,g+M),min(f-N,g+N))
            out[h,2]=max(v,out[h,2])
            if min(f-M,g+N,(f+g)//2)<=out[h,2]:
                continue
            assert 2*M<f-g<2*N
            if f-g>M+N:
                total=sum(aa)+sum(bb)
                ii,jj=len(aa)-ii,len(bb)-jj
                f,g=total+g,f-total
                M,N=total-N,total-M
            F,G=f-M,g+M
            assert 0<F-G<=N-M
            groups=[(v,k) for v,k in ((aa,ii),(bb,jj)) if 0<k<len(v)]
            step=gcd(*(x-v[0] for v,k in groups for x in v))
            assert step>0 and (N-M)%step==0
            target=(F-G+step)//(2*step)
            lattice=min(F-step*target,G+step*target)
            branches.setdefault(h,[]).append((lattice,groups,step,F,G,N-M))
    for h,bs in branches.items():
        bs.sort(key=lambda x:-x[0])
    return out.tolist(),branches,probes

def complete(out,branches):
    for h,(_,upper,path,*_) in enumerate(out):
        yield run((path,upper,branches.get(h,[])),exchanges)

def check_scan(*args):
    table,branches,_=scan_pair(*args)
    return [(row[0],row[1],optimum,optimum) for row,(optimum,*_) in zip(table,complete(table,branches))]

def task(case):
    key,_,cols=case
    rows=[]
    for mode in ['Horizon','Free']:
        domain,sites,floor,top=inputs(mode,cols)
        if top<=floor:continue
        normal,old,_=scan_pair(domain,sites,ELL,H,floor,0)
        merged,branches,probes=scan_pair(domain,sites,ELL,H,floor)
        for h,(raw,new,ans) in enumerate(zip(normal,merged,complete(merged,branches))):
            assert raw[0]==new[0] and raw[4:6]==new[4:6]
            assert new[2]<=ans[0]<=new[1]<=raw[0]
            if raw[0]<=floor:continue
            rows.append((mode,*key,h,*raw[:3],*new[1:],raw[7],raw[8],len(old.get(h,[])),
                         len(branches.get(h,[])),probes[h],*ans))
    return rows

FIELDS='mode year i j h count overlap path merged_cap merged_start exceptional cells full reduced tested passes original_tested original_passes original_left residual refinements exact searched depth half_sums'.split()
def compute(workers):
    with tempfile.TemporaryDirectory() as temp:
        build(temp)
        with ThreadPoolExecutor(workers) as pool:
            return [r for batch in pool.map(task,cases([2025,2026])) for r in batch]

def export(rows,filename):
    with open(filename,'w',newline='') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow(FIELDS)
        w.writerows(rows)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--csv',type=Path,default=ROOT/'results/fold.csv')
    args=parser.parse_args()
    if not __debug__:raise SystemExit('Enable assertions.')
    data=compute(args.workers)
    export(data,args.csv)
    print('PASS computed',len(data),'profiles above floor')
