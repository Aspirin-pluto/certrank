"""Compute path thresholds from scores, then replay every nonclipped maximiser.

Place path_caps.cpp and path_caps.py in experiments/. From the supplement root:
python -B experiments/path_caps.py --workers 4
No archived result, LP or subset-sum search is used as input.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,csv,ctypes as ct,os,subprocess,tempfile
import numpy as np
from profiles import ROOT,S,H,cases
from domain import Domain,A

C=60*S
ELL=C+1
FIELDS='year i j c n m h F base path overlap'.split()

def init(so):
    global scan
    scan=ct.CDLL(str(so)).path_caps
    t,z=ct.c_int,ct.c_int64
    a=np.ctypeslib.ndpointer(dtype=np.int64,flags="C_CONTIGUOUS")
    scan.argtypes=[t,a,t,a,z,z,z,a]
    scan.restype=None

def ids(seq,k,t):
    """Indices after t adjacent swaps, with k selected from seq."""
    n=len(seq)
    assert 0<=k<=n and 0<=t<=k*(n-k)
    if t==k*(n-k):return seq[n-k:]
    d,r=divmod(t,n-k)
    a=k-1-d
    return seq[:a]+[seq[a+r]]+seq[n-d:]

def replay(cols,sites,h,row):
    _,_,cap,_,_,ip,iq,i,j,beta,t=map(int,row)
    p,pl,_,s=map(int,sites[ip])
    q,ql,_,ss=map(int,sites[iq])
    assert ip<iq and s!=ss
    a,b=cols[s],cols[1-s]
    # Stable indices for tied observations. The two late groups are
    # ranked by increasing and decreasing runtime, respectively.
    def ordered(col):
        return sorted((k for k,v in enumerate(col) if C<v<=H),key=col.__getitem__)
    u,v=ordered(a),ordered(b)
    ea=[k for k in reversed(u) if a[k]<=p-pl]
    eb=[k for k in v if b[k]<=p-pl]
    la=[k for k in u if a[k]>p-pl]
    lb=[k for k in reversed(v) if b[k]>p-pl]
    alpha=h-i-j-beta
    assert 0<=alpha<=len(la) and 0<=beta<=len(lb)
    stop=i*(len(ea)-i)
    ha=set(ids(ea,i,min(t,stop))+la[:alpha])
    hb=set(ids(eb,j,max(0,t-stop))+lb[:beta])
    assert len(ha)+len(hb)==h
    def price(col,hidden,replace,z,left):
        cost=0
        for k,v in enumerate(col):
            if k in hidden:v=replace
            cost+=v if v<=z-left else 2*z
        return cost
    x=price(b,hb,ELL,p,pl)-price(a,ha,H,p,pl)
    y=price(a,ha,ELL,q,ql)-price(b,hb,H,q,ql)
    assert min(x,y)==cap

def task(job):
    key,_,cols=job
    dom=Domain(cols)
    F=max(dom.signs(C))
    if dom.R<=F:return []
    # Direct PAR-2 at solve events and at the left limits of those events.
    raw=np.asarray(cols,dtype=np.int64)
    times=sorted({A,ELL,H}|{int(t) for t in raw.ravel() if A<=t<=H})
    clock=np.repeat(times,2)[1:]
    left=np.arange(len(clock))%2
    price=np.where(raw[None,:,:]<=(clock-left)[:,None,None],raw[None,:,:],2*clock[:,None,None])
    lead=price[:,1,:].sum(1)-price[:,0,:].sum(1)
    sites=np.column_stack((clock,left,np.abs(lead),lead<0))[np.abs(lead)>F]
    runs=np.array([(t,s) for s,col in enumerate(cols) for t in col if C<t<=H],dtype=np.int64)
    m=len(runs)
    assert m>0
    out=np.full((m+1,11),-1,dtype=np.int64)
    out[:,:5]=F
    scan(m,runs,len(sites),sites,ELL,H,F,out)
    assert np.all(out[0,:5]==dom.R)
    assert np.all(out[:-1,0]>=out[1:,0])
    assert np.all(out[:-1,2]>=out[1:,2])
    assert np.all(out[:-1,2]+out[1:,2]>=2*out[1:,3])
    data=[]
    for h in range(m,-1,-1):
        count,base,path,ov,ex=map(int,out[h,:5])
        assert F<=ex<=base<=path<=ov<=count
        if path>F:replay(cols,sites,h,out[h])
        if count>F:data.append((*key,C//S,len(cols[0]),m,h,F,base,path,ov))
    return data

def run(workers,target):
    pairs=rows=replayed=0
    with tempfile.TemporaryDirectory() as tmp:
        so=Path(tmp)/'path_caps.so'
        subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-fPIC','-shared',str(Path(__file__).with_suffix('.cpp')),'-o',str(so)],check=True)
        with ProcessPoolExecutor(workers,initializer=init,initargs=(so,)) as pool,target.open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow(FIELDS)
            for data in pool.map(task,cases([2025,2026]),chunksize=2):
                if data:
                    w.writerows(data)
                    pairs+=1
                    rows+=len(data)
                    replayed+=sum(r[-2]>r[-4] for r in data)
    print('PASS path bounds and witnesses:',pairs,'pairs,',rows,'thresholds,',replayed,'nonclipped witnesses.')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Run with assertions enabled.')
    p=argparse.ArgumentParser()
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--out',type=Path,default=ROOT/'results/path_caps.csv')
    z=p.parse_args()
    run(z.workers,z.out)
