"""Certify every nonempty [P_h,I_h) from the two raw releases.

Run python -B experiments/exchange_layers.py in the study root.
Both C++ scans read only raw logs. Reference CSVs are opened after search.
--repeat 3 adds matched, single-process timings, never written into the CSV.
"""
import argparse
from bisect import bisect_right
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from math import comb, gcd
from pathlib import Path
import os
import tempfile
from statistics import median
from time import perf_counter
import numpy as np

from profiles import ROOT, H, S, cases
import anchored, frontier, path_caps, capacity
from check_witnesses import sweep
from domain import Domain

ELL = 60*S+1


def split_data(cols, sites, floor):
    """Retain only branches with an upper bound strictly above the path."""
    events = np.asarray(sites, dtype=np.int64)
    runs = np.asarray([(t,s) for s,col in enumerate(cols) for t in col if ELL<=t<=H],
                      dtype=np.int64)
    m = len(runs)
    path = np.full((m+1,11),-1,dtype=np.int64)
    path[:,:5] = floor
    path_caps.scan(m,runs,len(events),events,ELL,H,floor,path)
    raw = np.zeros_like(path)
    with tempfile.TemporaryDirectory() as tmp:
        file = os.fsencode(Path(tmp)/"candidates")
        frontier.lib(m,runs,len(events),events,ELL,H,floor,raw,np.zeros(2,dtype=np.int64),file)
        candidates = np.fromfile(file,dtype=np.int64).reshape(-1,10)
    assert np.array_equal(path[:,3],np.maximum(floor,raw[:,3]))
    assert np.all(path[:,2]>=np.maximum(raw[:,2],raw[:,4]))
    grouped = {h:(int(r[2]),int(r[3]),[]) for h,r in enumerate(path) if r[2]<r[3]}
    late = [sorted(t for t in col if ELL<=t<=H) for col in cols]
    for row in candidates:
        h,upper,ip,iq,i,j,f,g,M,N = map(int,row)
        if h not in grouped or upper<=grouped[h][0]:
            continue
        p,left,_,s = sites[ip]
        at,bt = late[s],late[1-s]
        a = [2*p-t for t in reversed(at[:bisect_right(at,p-left)])]
        b = [t-ELL for t in bt[:bisect_right(bt,p-left)]]
        assert M==sum(a[:i])+sum(b[:j]) and N==sum(a[len(a)-i:])+sum(b[len(b)-j:])
        assert 2*M<f-g<2*N and upper==(f+g)//2
        # Orient to the nearer extreme by complementing both quotas.
        if f-g>M+N:
            total = sum(a)+sum(b)
            i,j = len(a)-i,len(b)-j
            f,g = total+g,f-total
            M,N = total-N,total-M
        F,G = f-M,g+M
        assert 0<F-G<=N-M
        groups = [(v,k) for v,k in ((a,i),(b,j)) if 0<k<len(v)]
        step = gcd(*(x-v[0] for v,k in groups for x in v))
        assert step>0 and (N-M)%step==0
        target = (F-G+step)//(2*step)
        lattice = min(F-step*target,G+step*target)
        grouped[h][2].append((lattice,groups,step,F,G,N-M))
    for _,upper,branches in grouped.values():
        assert max((f+g)//2 for _,_,_,f,g,_ in branches)==upper
        branches.sort(key=lambda x:-x[0])
    return grouped


def read_pair(job):
    key,_,cols = job
    b,R,F,_,_,sites = anchored.domain(cols)
    ans = {}
    for mode in ('Horizon','Free'):
        if mode=='Horizon':
            data = cols[1-b],cols[b]
        else:
            both = Domain(cols)
            F,R = max(both.signs(ELL-1)),both.R
            sites = sorted(((z,int(l),abs(g),int(g<0)) for (z,l),g in sweep(*cols).items()
                            if abs(g)>F),key=lambda s:(s[0],-s[1]))
            data = cols
        if R>F:
            for h,record in split_data(data,sites,F).items():
                ans[(mode,*key,h)] = record
    return ans


def raw_records(workers):
    records = {}
    with tempfile.TemporaryDirectory() as tmp:
        anchored.compile_scans(tmp)
        with ThreadPoolExecutor(workers) as pool:
            for data in pool.map(read_pair,cases([2025,2026])):
                records.update(data)
    return records


def half_sums(groups, sizes, limit):
    """Sorted distinct penalties under the cap for one side of this layer."""
    total = {0}
    for costs,k in zip(groups,sizes):
        if not k:
            continue
        layers = [total]+[set() for _ in range(k)]
        for idx,c in enumerate(costs):
            if c>limit:
                break
            for r in range(min(idx+1,k),max(0,k-len(costs)+idx),-1):
                layers[r].update(x+c for x in layers[r-1] if x<=limit-c)
        total = layers[k]
    return sorted(total)


def exchanges(branch,best):
    """Meet the two sides of each exchange; stop at the lattice bound."""
    cap,groups,step,F,G,span = branch
    removed,added = [],[]
    radius = 0
    for v,k in groups:
        removed.append([(v[k-1]-x)//step for x in reversed(v[:k])])
        added.append([(x-v[k-1])//step for x in v[k:]])
        radius += min(k,len(v)-k)
    if len(groups)==1:
        removed.append([])
        added.append([])
    sides = removed+added
    mins,maxs = [],[]
    for costs in sides:
        lo,hi = [0],[0]
        for x,y in zip(costs,reversed(costs)):
            lo.append(lo[-1]+x)
            hi.append(hi[-1]+y)
        mins.append(lo)
        maxs.append(hi)
    depth = nsum = 0
    for t in range(1,radius+1):
        possible = False
        for r in range(t+1):
            sizes = (r,t-r,r,t-r)
            if any(k>=len(x) for x,k in zip(mins,sizes)):
                continue
            low,high = (best-G)//step+1,(F-best-1)//step
            costs = [x[k] for x,k in zip(mins,sizes)]
            if sum(costs)>high:
                continue
            possible = True
            if sum(x[k] for x,k in zip(maxs,sizes))<low:
                continue
            depth = t
            l = half_sums(removed,sizes[:2],high-sum(costs[2:]))
            u = half_sums(added,sizes[:2],high-sum(costs[:2]))
            nsum += len(l)+len(u)
            i,j = 0,len(u)-1
            while i<len(l) and j>=0:
                x = (l[i]+u[j])*step
                best = max(best,min(F-x,G+x))
                if best==cap:
                    return best,depth,nsum
                if 2*x<=F-G:
                    i += 1
                else:
                    j -= 1
        if not possible:
            break
    return best,depth,nsum


def bitsets(branch,best):
    """Same gcd, starting bound, split order and lattice test as exchanges."""
    cap,groups,step,F,G,span = branch
    bits = capacity.reachable([capacity.shifts(v,k) for v,k in groups],step)
    assert (bits.bit_length()-1)*step==span
    below,above = capacity.bracket(bits,(F-G)//(2*step))
    val = max(min(F-step*z,G+step*z) for z in (below,above))
    return max(best,val),0,bits.bit_length()


def run(row,algorithm):
    best,upper,branches = row
    count = depth = work = 0
    for branch in branches:
        if branch[0]<=best:
            break
        best,t,n = algorithm(branch,best)
        depth = max(depth,t)
        count += 1
        work += n
    return best,count,depth,work


def model(branch,t):
    """Counts before sum deduplication and score pruning, not time or bytes."""
    _,groups,*_ = branch
    # Conventional balanced split. Each half enumerates subsets of every
    # partial size that can be completed to the prescribed quota.
    sizes = [0,0]
    counts = [1,1]
    for v,k in groups:
        n = len(v)
        a = n//2+int(n%2 and sizes[0]<=sizes[1])
        for s,x in enumerate((a,n-a)):
            sizes[s] += x
            counts[s] *= sum(comb(x,j) for j in range(max(0,k-n+x),min(x,k)+1))
    # The exchange algorithm pairs r removals with r additions. Count only
    # quota-compatible half subsets, not the Cartesian products of the halves.
    lengths = [(k,len(v)-k) for v,k in groups]
    if len(lengths)==1:
        lengths.append((0,0))
    (a,b),(c,d) = lengths
    layers = 0
    for r in range(1,t+1):
        for u in range(max(0,r-min(c,d)),min(a,b,r)+1):
            layers += comb(a,u)*comb(c,r-u)+comb(b,u)*comb(d,r-u)
    return layers,sum(counts)


def solve(rows):
    result = {}
    for key,row in rows.items():
        best,upper,branches = row
        depth = nsum = layer_model = half_model = n = 0
        for branch in branches:
            if branch[0]<=best:
                break
            best,t,work = exchanges(branch,best)
            n += 1
            depth = max(depth,t)
            nsum += work
            cm,hm = model(branch,t)
            layer_model += cm
            half_model += hm
        exact,count,_,bits = run(row,bitsets)
        assert (best,n)==(exact,count)
        result[key] = (row[0],upper,best,len(branches),n,depth,nsum,bits,layer_model,half_model)
    return result


def measure(rows,result,repeat):
    """Alternate order; one CPU process; do not include shared prep or files."""
    trials = {alg:[] for alg in (exchanges,bitsets)}
    for r in range(repeat):
        for alg in list(trials)[::1 if r%2==0 else -1]:
            start = perf_counter()
            ans = {k:run(row,alg) for k,row in rows.items()}
            trials[alg].append(perf_counter()-start)
            assert all((x[0],x[1])==(result[k][2],result[k][4]) for k,x in ans.items())
    for alg,times in trials.items():
        print(alg.__name__, 'seconds', [round(t,5) for t in times], 'median',round(median(times),5))


def evaluate(result,file):
    """No reference is available to the search. Validate the full key sets."""
    from path_summary import selected
    refs = {}
    free = {(key,r['h']):r['path'] for key,r in selected('results/path_caps')}
    for mode,src in [('Horizon','anchor_caps'),('Free','caps')]:
        for key,r in selected('results/'+src):
            h,I,Z = r['h'],r['overlap'],r['exact']
            P = r['path'] if mode=='Horizon' else free[key,h]
            assert P<=Z<=I
            if P<I:
                refs[(mode,*key,h)] = P,I,Z
    assert refs.keys()==result.keys()
    assert all(refs[k]==r[:3] for k,r in result.items())
    windows = {}
    with (ROOT/'results/two_windows.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            k = (row['mode'],*(int(row[s]) for s in ('year','i','j','h')))
            assert k in refs and k not in windows
            low,high = int(row['low']),int(row['high'])
            P,I,Z = refs[k]
            assert P<=low<high<=I and max(low,min(high,Z))==int(row['reference'])
            windows[k] = 'open' if int(row['shorter_to'])<int(row['optimal_from']) else 'closed'
    for mode,sizes in [('Horizon',(761,616,273)),('Free',(843,712,298))]:
        for group,size in zip(('all','strict','open'),sizes):
            chosen = [v for k,v in result.items() if k[0]==mode and
                      (group=='all' or (group=='strict' and k in windows) or
                       (group=='open' and windows.get(k)=='open'))]
            assert len(chosen)==size
            dist = Counter(r[5] for r in chosen)
            print(mode,group,size,'depths from 0',[dist[i] for i in range(max(dist)+1)])
            print(' searched, half sums, final bit positions, layer/half models',
                  *(sum(r[i] for r in chosen) for i in (4,6,7,8,9)))
    with file.open('w',newline='') as stream:
        w = csv.writer(stream,lineterminator='\n')
        w.writerow('mode year i j h stratum path overlap result candidates searched depth half_sums final_bits layer_model balanced_model'.split())
        for k,v in sorted(result.items()):
            w.writerow((*k,windows.get(k,'other'),*v))
    print('PASS raw-scan thresholds, matched exact searches, archive and interval checks')


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--repeat',type=int,default=0)
    p.add_argument('--csv',type=Path,default=ROOT/'results/exchange_layers.csv')
    a = p.parse_args()
    rows = raw_records(a.workers)
    result = solve(rows)
    if a.repeat>0:
        measure(rows,result,a.repeat)
    evaluate(result,a.csv)


if __name__=='__main__':
    main()
