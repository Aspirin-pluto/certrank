"""Minimum number of hidden intervals at each exact margin ceiling.
Only fixed deadlines in 2025 and 2026. No bound from the four-block theorem
is imposed. The sample has 400 instances, times in integer microseconds.
"""
import csv,ctypes as ct,subprocess,os,tempfile
from itertools import groupby,accumulate
from pathlib import Path
import numpy as np
from profiles import ROOT,S,H,load
from three_blocks import verify
ell=60*S+1
def kernel(tmp):
    so=Path(tmp)/'frag.so'
    subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-shared','-fPIC',str(Path(__file__).with_suffix('.cpp')),'-o',str(so)],check=True)
    f=ct.CDLL(str(so)).choose
    i,t,v,u=ct.c_int,ct.c_int64,np.ctypeslib.ndpointer(dtype=np.int64,flags='C_CONTIGUOUS'),np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS')
    f.restype=i;f.argtypes=[i,i,i,v,i,i,i,v,t,t,i,u]
    return f
def solve(f,t,p,F,G,h,Z,limit=None):
    a,b,c,d=[sorted([(int(r),k) for k,r in enumerate(t.ravel()) if k%2==s and ell<=r<=H and (r>p)==late],reverse=not late) for late in (False,True) for s in (0,1)]
    x=np.array([2*p-r for r,k in a],dtype=np.int64)
    y=np.array([r-ell for r,k in b],dtype=np.int64)
    pref=lambda v:list(accumulate(map(int,v),initial=0))
    X,Y=pref(x),pref(y)
    A,B,R=pref(r-ell for r,k in c),pref(H-r for r,k in reversed(d)),pref(H-r for r,k in d)
    u,v=F-Z,G-Z
    best=h+1 if limit is None else limit+1; ids=None
    for i in range(min(h,len(a))+1):
        if X[i]>u:break
        for j in range(min(h-i,len(b))+1):
            mn=X[i]+Y[-1]-Y[len(b)-j];mx=X[-1]-X[len(a)-i]+Y[j]
            if mn>u:break
            for beta in range(max(0,h-i-j-len(c)),min(h-i-j,len(d))+1):
                alpha=h-i-j-beta
                hi=u-beta*(2*p-ell)
                if hi<mn:break
                for last in ([True,False] if 0<beta<len(d) and j else [True]):
                    lo=i*(2*p-ell)+j*(H-ell)+A[alpha]+(B if last else R)[beta]-v
                    if max(lo,mn)>min(hi,mx):continue
                    fixed=int(alpha>0)+int(beta>0)
                    if fixed>=best:continue
                    z=np.empty(i+j,dtype=np.int32)
                    s=f(len(a),i,int(alpha>0),x,len(b),j,int(beta>0 and (not last or beta==len(d))),y,lo,hi,best-fixed,z)
                    if s+fixed<best:
                        best=s+fixed
                        rows=[a[k] for k in z[:i]]+[b[k] for k in z[i:]]+c[:alpha]+(d[len(d)-beta:] if last else d[:beta])
                        ids=sorted(k for r,k in rows)
    if limit is not None and ids is None:return None
    assert ids is not None
    A1,B1,g1,g2=verify(t,p,ids,h,Z-1,best)
    if limit is None:assert min(g1,g2)==Z
    return (best,A1,B1,' '.join(map(str,ids)))
def main():
    q=ROOT/'audit'
    src=[{k:int(v) for k,v in r.items()} for r in csv.DictReader((q/'record_curve.csv').open()) if r['year'] in ('2025','2026')]
    key=lambda r:(r['year'],r['i'],r['j'],r['p'])
    groups=[list(v) for k,v in groupby(src,key)]
    with tempfile.TemporaryDirectory() as tmp,(q/'fragmentation.csv').open('w',newline='') as fp:
        wr=csv.writer(fp,lineterminator='\n')
        wr.writerow('year i j p h k exact segments A_count B_count hidden_ids'.split())
        opt=kernel(tmp)
        data={y:load(y)[2] for y in (2025,2026)}
        for phase in (0,1):
            for g in groups:
                y,i,j,p=key(g[0])
                w=data[y][:,[i,j]]
                first=np.where(w<=p*S,w,2*p*S).sum(axis=0)
                if first[0]>first[1]:w=w[:,::-1].copy()
                F=int(abs(first[1]-first[0]));G=int(w[:,0].sum()-w[:,1].sum())
                for r in (g[-1:] if not phase else g[:-1]):
                    z=solve(opt,w,p*S,F,G,r['h'],r['exact'])
                    wr.writerow([*key(r),r['h'],r['k'],r['exact'],*z])
                fp.flush()
            print('PASS',phase,flush=True)
if __name__=='__main__':main()
