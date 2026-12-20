"""CPU checks on the later Fixed sample. Input = two 400-element score vectors, p and H.
Separate targets: solve the unrestricted minimum from scratch and return the whole
feasible curve, or score one budget supplied to Two and Swap.
Local timings go to build/benchmark/measure_fixed.csv at the repository root.
"""
import sys, os, tempfile, csv, resource, time, statistics as st, platform, subprocess
if not __debug__:
    raise SystemExit('Enable Python assertions.')
import numpy as np
from profiles import ROOT,H,S,load
from swap_budget import costs, improve
from tick_budget import tick_search
from exchange_layers import run
from tolerance import key,rows
import fold,block_score,flexible,min_total_dev
def curve(w,p,opt):
    ell=60*S+1
    a,b=np.where(w<=p,w,2*p).sum(axis=0)
    F=int(b-a)
    G=int(w[:,0].sum()-w[:,1].sum())
    sites=[(p,0,F,0),(H,0,G,1)]
    tab,br,_=fold.scan_pair(w.T.tolist(),sites,ell,H,400*S,0)
    limit=max(h for h,r in enumerate(tab) if r[1]>400*S)
    exact=[run((tab[h][2],tab[h][1],br.get(h,[])),opt)[0] for h in range(limit+1)]
    use=max(h for h,x in enumerate(exact) if x>400*S)
    return use,limit,tab[use][2],exact[:use+1]
def two(w,p,h,fun,other):
    ids,lead,loss=costs(w,p)
    orders=[]
    for s in [0,1]:
        ix=np.flatnonzero(ids%2==s)
        orders.append(ix[np.argsort(w.ravel()[ids[ix]],kind='stable')])
    a,b=[w.ravel()[ids[x]].tolist() for x in orders]
    best,(_,_,i,r,j,t)=block_score.score(fun,a,b,[(p,0,int(lead[0]))],h,int(lead[1]))
    mask=np.zeros(len(ids),bool)
    mask[orders[0][i:i+r]]=True
    mask[orders[1][j:j+t]]=True
    for o in (orders[0],orders[1][::-1]):
        z=np.zeros(4,dtype=np.int64)
        x,y=loss[:,o].copy()
        score=other(len(o),x,y,*lead,h,best,z)
        if score>best:
            i,r,j,t=z
            mask[:]=False
            mask[o[i:i+r]]=True
            mask[o[j:j+t]]=True
            best=score
    return best,(ids,lead,loss,mask)

def main():
    output = ROOT.parent/'build'/'benchmark'/'measure_fixed.csv'
    output.parent.mkdir(parents=True, exist_ok=True)
    print(platform.system(),platform.machine(),platform.python_version(),np.__version__)
    with open('/proc/cpuinfo') as info:
        print(next((z.strip() for z in info if 'model name' in z), platform.processor()))
    print(subprocess.check_output([os.getenv('CXX','c++'),'--version'],text=True).splitlines()[0])
    c=time.process_time_ns
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        pending = os.path.join(tmp, output.name)
        with open(pending, 'w', newline='') as f:
            measure(tmp, f, c)
        os.replace(pending, output)
    print('Local CPU measurements:', output)


def measure(tmp, f, c):
    fold.build(tmp)
    opt=tick_search(min_total_dev.build(tmp));fun=block_score.engine(tmp);other=flexible.lib(tmp)
    sets={y:load(y)[2] for y in (2025,2026)}
    tests={key(v):v for v in rows('direct_fixed')}
    heur={key(v):v for v in rows('flexible')
          if v['h'] == tests[key(v)]['m'] - tests[key(v)]['exact1']}
    targets={k:[] for k in tests}
    for v in rows('record_curve'):targets[key(v)].append(v['exact'])
    assert len(tests)==72 and tests.keys()==heur.keys()
    out=csv.writer(f,lineterminator='\n')
    out.writerow('year i j p trial h upper_h path_matches_min two_ns swap_incr_ns exact_curve_ns'.split())
    times={k:[] for k in tests}
    for trial in range(6):
        hits=0
        for k in (list(tests) if trial%2 else reversed(tests)):
            d=tests[k]; w=sets[k[0]][:,[d['A'],d['B']]];p=d['p']*S
            h=d['m']-d['exact1']
            t0=c()
            best,args=two(w,p,h,fun,other)
            t1=c()
            _,leads,_=improve(*args)
            t2=c()
            u,limit,pat,exact=curve(w,p,opt)
            t3=c()
            assert best==heur[k]['two'] and min(leads)==heur[k]['local']
            assert u==h and exact==targets[k]
            if limit==h and pat>400*S:hits+=1
            if trial:
                times[k].append((t1-t0,t2-t1,t3-t2))
                out.writerow([*k,trial,h,limit,int(limit==h and pat>400*S),*times[k][-1]])
        assert hits == len(tests)
    print('Path and overlap certify the minimum',hits,len(tests))
    z=np.array([np.median(j,axis=0) for j in times.values()])/1e6
    for name,v in [('Two',z[:,0]),('Swap extra',z[:,1]),('Two+Swap',np.array([np.median([t[0]+t[1] for t in arr]) for arr in times.values()])/1e6),('Exact curve',z[:,2])]:
        print(name,'median max CPU ms',st.median(v),max(v))
    print('Peak RSS KiB (whole process)',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

if __name__=='__main__':main()
