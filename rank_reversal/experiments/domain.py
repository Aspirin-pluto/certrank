"""Exact eligibility of all margins and release times from realised solver columns.

Expected input: iterable of ((year, i, j), solver_names, (column1, column2)),
times in integer ticks, failures greater than H. No disclosure optimisation.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from pathlib import Path
import sys

S=10**6
A=30*S
H=5000*S

class Domain:
    def __init__(self, cols, a=A, h=H):
        self.a=a
        self.h=h
        assert 0 < a < h and len(cols[0])==len(cols[1])
        self.n=len(cols[0])
        totals=Counter()
        start=0; slope=0
        for s,col in enumerate(cols):
            for t in col:
                if t<=h: totals[t]+=1-2*s
        self.sorted=[]
        self.prefix=[]
        for col in cols:
            tt=sorted(t for t in col if t<=h)
            self.sorted.append(tt)
            ps=[0]
            for t in tt: ps.append(ps[-1]+t)
            self.prefix.append(ps)
        self.times=[];self.val=[];self.slope=[];self.maxima=[];self.minima=[]
        totals[a]+=0;totals[h]+=0
        last=g=grad=0
        hi=lo=None
        for t,balance in sorted(totals.items()):
            g+=(t-last)*grad
            if t>a: hi,lo=max(hi,g),min(lo,g)
            g+=t*balance
            grad+=2*balance
            if t>=a:
                if hi is None:hi=lo=g
                else:hi,lo=max(hi,g),min(lo,g)
                self.times.append(t)
                self.val.append(g)
                self.slope.append(grad)
                self.maxima.append(hi)
                self.minima.append(lo)
            last=t
        self.R=min(hi,-lo)

    def signs(self,c):
        """Maximal guaranteed total leads through public information."""
        assert self.a<=c<self.h
        k=bisect_right(self.times,c)-1
        ell=c+1
        g=self.val[k]+self.slope[k]*(ell-self.times[k])
        now=[max(self.maxima[k],g),-min(self.minima[k],g)]
        adverse=[]
        for t,ps in zip(self.sorted,self.prefix):
            known=bisect_right(t,c)
            base=ps[known]+2*self.h*(self.n-len(t))
            pending=len(t)-known
            adverse.append((base+ell*pending,base+self.h*pending))
        for j in (0,1):
            now[j]=max(now[j],adverse[1-j][0]-adverse[j][1])
        return now

    def first(self,eta):
        """First c with at least one public win at total margin eta."""
        if max(self.signs(self.h-1))<=eta:return self.h
        lo=self.a;hi=self.h-1
        while lo<hi:
            mid=(lo+hi)//2
            if max(self.signs(mid))<=eta:lo=mid+1
            else:hi=mid
        return lo

def run(it,base):
    rows=[]
    for key,names,cols in it:
        d=Domain(cols)
        r=d.R
        row=dict(year=key[0],i=key[1],j=key[2],n=d.n,R=r)
        for c in [30,60,300,600,1000,3600]:
            vals=d.signs(c*S)
            row['F'+str(c)]=max(vals)
            row['P'+str(c)]=min(vals)
        for name,eta in [('any',r-1),('one',d.n*S)]:
            row['first_'+name]=d.first(eta) if r>eta>=0 else -1
        rows.append(row)
    with open(base,'w',newline='') as f:
        out=csv.DictWriter(f,list(rows[0]))
        out.writeheader();out.writerows(rows)
    return rows

def stats(rows):
    print('set',len(rows),Counter(r['year'] for r in rows))
    for c in [30,60,300,600,1000,3600]:
        events=Counter()
        def cond(r):return r['F'+str(c)]<r['R']
        for r in rows:
            if cond(r):
                events[r['F'+str(c)]]+=1
                events[r['R']]-=1
        n=rows[0]['n'];assert all(r['n']==n for r in rows)
        peak=active=0;start=end=-1
        for e,z in sorted(events.items()):
            if z==0:continue
            if active==peak:end=e
            active+=z
            if active>peak:peak=active;start=e
        print('c',c,'any',sum(map(cond,rows)),'peak',peak,'interval',(start/(n*S),end/(n*S)))
        for eps in [0,1]:
            et=eps*S*n
            sc=Counter((r['F'+str(c)]>et)+(r['P'+str(c)]>et) for r in rows if r['R']>et)
            print('  eps',eps,dict(sc))
    for name in ['one','any']:
        print('latest',name,max((r['first_'+name],r['year'],r['i'],r['j']) for r in rows))
if __name__=='__main__':
    from profiles import cases,ROOT
    rows=run(cases([2021,2022,2023,2024,2025,2026,20260]),ROOT/'results/domains.csv')
    for years in [range(2021,2025),[2025],[2026]]:
        stats([r for r in rows if r['year'] in years])
