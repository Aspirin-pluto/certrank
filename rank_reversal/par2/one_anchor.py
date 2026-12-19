"""Choose one individually cheapest budget, then reoptimise both the list
and the other budget. Allow both orders and all real budgets."""
from pathlib import Path
import os, argparse, csv, json, subprocess, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import continuous as ct
import par2_exact as ex
ROOT=Path(__file__).resolve().parents[1]


def check(l,u,t,ind,show,loc,side):
    num,den,eps=map(int,loc)
    num,den=ct.D*num+eps,ct.D*den
    assert ex.START*den<=num<=ct.H*den
    def cost(a):
        z=a*den
        return np.where(z<=num,z,2*num)
    low,high,full=map(cost,(l,u,t))
    initial=int(low[:,1-side].sum()-high[:,side].sum())
    gains=np.where(ind%2==side,(high-full).ravel()[ind],(full-low).ravel()[ind])
    k=int((initial+np.sort(gains)[::-1].cumsum()<=ct.N*ct.S*den).sum())+1
    low.flat[show]=full.ravel()[show]
    high.flat[show]=full.ravel()[show]
    gap=int(low[:,1-side].sum()-high[:,side].sum())
    assert gap>ct.N*ct.S*den and k<=len(show), (loc,gap,ct.N*ct.S*den,k,len(show))
    return dict(num=num,den=den,gap=gap,one=k)


def run(args):
    z,row=args
    l,u,t,ind,pos,neg=ex.prepare(z)
    knots=ex.knots(l,u,t)
    truth=ex.curves(t,knots,'par2')
    a,h,kp,n=ct.domain(knots,truth,l,u,t,ind,0,pos)
    b,g,kq,r=ct.domain(knots,truth,l,u,t,ind,1,neg)
    assert (kp,kq)==(row['kpos'],row['kneg'])
    def sites(old):return [(int(v),1,-int(f)) for v,f in old[1]]
    out=dict(year=row['year'],i=row['i'],j=row['j'])
    for side,(x,y,P,Q) in enumerate([(a,neg[0],h,sites(neg)),(pos[0],b,sites(pos),g)]):
        q,ids,meta=ct.solve(x,y,-1)
        # Reversing both arrays changes the split tree. Exclude hiding q+1.
        assert ct.solve(x[::-1],y[::-1],q)[0]==q
        show=np.delete(ind,ids).tolist()
        p=check(l,u,t,ind,show,P[meta[0]],0)
        w=check(l,u,t,ind,show,Q[meta[1]],1)
        assert [p,w][side]['one']==[kp,kq][side]
        out['ab'[side]]=dict(k=len(show),positive=p,negative=w,disclosed=show)
        assert row['free']<=len(show)<=row['individual']
    out['anchor']=min(out['a']['k'],out['b']['k'])
    assert out['anchor']<=row['reuse']
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=3)
    opts=parser.parse_args()
    with (ROOT/'results/paired.csv').open() as f:
        rows={tuple(int(row[x]) for x in ['year','i','j']):{k:int(v) for k,v in row.items()}
              for row in csv.DictReader(f) if row['initial_signs']=='0'}
    args=[(z,rows[z[:3]]) for z in ex.eligible(ROOT) if z[:3] in rows]
    assert len(args)==len(rows)==280
    with tempfile.TemporaryDirectory() as temp:
        src=Path(temp)/'solve.cpp'
        lib=str(Path(temp)/'solve.so')
        text=(ROOT/'par2/par2_search.cpp').read_text()
        assert text.count('I(1) << 22')==1
        src.write_text(text.replace('I(1) << 22','I(1) << 18'))
        subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-shared','-fPIC',str(src),'-o',lib],check=True)
        with ProcessPoolExecutor(opts.workers,initializer=ex.init,initargs=(lib,)) as p:
            res=list(p.map(run,args))
    path=ROOT/'results/one_anchor.jsonl'
    with path.open('w') as f:
        for z in res:print(json.dumps(z,separators=(',',':')),file=f)
    print('One cheapest budget',len(res),'records',sum(z['anchor'] for z in res),
          'matches',sum(z['anchor']==row['free'] for z,(_,row) in zip(res,args)))
if __name__=='__main__':main()
