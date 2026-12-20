"""Replay the entire >1 s disclosure range of each fixed-site reversal."""
from pathlib import Path
import os, tempfile, csv, ctypes as ct, subprocess
import numpy as np
from itertools import combinations
from profiles import ROOT,H,S,load
import min_total_dev,block_score,fold
from tick_budget import tick_search
from exchange_layers import run
ell=60*S+1
def window(tmp):
    so=Path(tmp)/'window.so'
    subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-fPIC','-shared',str(Path(__file__).with_name('windows.cpp')),'-o',str(so)],check=True)
    f=ct.CDLL(str(so)).wins
    t,i,v=ct.c_int64,ct.c_int,np.ctypeslib.ndpointer(dtype=np.int64,flags='C_CONTIGUOUS')
    f.restype=None
    f.argtypes=[t]*5+[i,v,i,v,i,v]
    return f

def observe(y,ff,opt,dual):
    _,names,w=load(y)
    n=len(w)
    for p in [1000,2500]:
        t=p*S
        early=np.where(w<=t,w,2*t).sum(axis=0)
        late=w.sum(axis=0)
        for i,j in combinations(range(len(names)),2):
            F,G=int(early[j]-early[i]),int(late[i]-late[j])
            if min(abs(F),abs(G))<=n*S or F*G<=0:continue
            x,y0=(i,j) if F>0 else (j,i)
            F,G=abs(F),abs(G)
            c=[w[:,k].tolist() for k in [x,y0]]
            a,b=[sorted(s for s in col if ell<=s<=H) for col in c]
            m=len(a)+len(b)
            if F-sum(2*t-s for s in a if s<=t)-sum(s-ell if s<=t else 2*t-ell for s in b)>n*S: continue
            if G-sum(s-ell for s in a)-sum(H-s for s in b)>n*S:continue
            sites=[(t,0,F,0),(H,0,G,1)]
            tab,br,_=fold.scan_pair(c,sites,ell,H,n*S,0)
            end=max(h for h,r in enumerate(tab) if r[1]>n*S)
            Z=[run((tab[h][2],tab[h][1],br.get(h,[])),opt)[0] for h in range(end+1)]
            hmax=max(h for h,z in enumerate(Z) if z>n*S)
            V=np.zeros((hmax+1,8),dtype=np.int64)
            ff(t,H,ell,F,G,len(a),np.asarray(a,dtype=np.int64),len(b),np.asarray(b,dtype=np.int64),hmax,V)
            for h,z in enumerate(Z[:hmax+1]):
                I,W,s,l,u,v,o1,o2=map(int,V[h])
                assert I==tab[h][1] and s+l+u+v==h and n*S<z<=I
                A=sorted([r for r in a if r<=t],reverse=True)[o1:o1+s]+[r for r in a if r>t][:u]
                B=[r for r in b if r<=t][o2:o2+l]+[r for r in reversed(b) if r>t][:v]
                assert len(A)+len(B)==h
                assert W==min(F-sum(2*t-r for r in A if r<=t)-sum((r if r<=t else 2*t)-ell for r in B),G-sum(r-ell for r in A)-sum(H-r for r in B))
                two,_=block_score.score(dual,a,b,[sites[0][:3]],h,G)
                P=tab[h][2]
                assert max(P,W,two)<=z and (not h or min(Z[h-1],V[h-1,1],tab[h-1][2])>=I)
                yield [y,i,j,p,n,m,h,m-h,two,W,P,z,I,s,l,u,v,o1,o2]
def main():
    dest=ROOT/'audit'/'record_curve.csv'
    with tempfile.TemporaryDirectory() as tmp,dest.open('w',newline='') as fp:
        fold.build(tmp)
        ff,opt,dual=window(tmp),tick_search(min_total_dev.build(tmp)),block_score.engine(tmp)
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow('year i j p n m h k blocks window path exact upper earlyA earlyB lateA lateB startA startB'.split())
        for y in (2025,2026,2021,2022,2023,2024,20260):
            case=set();count=0
            for row in observe(y,ff,opt,dual):
                writer.writerow(row);case.add(tuple(row[:4]));count+=1
            fp.flush()
            print(y,len(case),count,flush=True)
if __name__=='__main__': main()
