from pathlib import Path
import re,os,sys,csv
from ast import literal_eval
from decimal import Decimal
from collections import defaultdict,Counter
from itertools import combinations,accumulate
from bisect import bisect_right
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'experiments'))
work=Path(__file__).resolve().parent
import tempfile
import fold,profiles
from exchange_layers import run,bitsets
from tails import tails
def ticks(v):
    d=Decimal(str(v))*100;assert d==int(d)
    return int(d)
def log25(label):
    src=(base/f'data/raw/sc2025/main-{label}.tex').read_text()
    label=dict(re.findall(r'\\newcommand\{\\solver(.)\}\{(.*?)\}',src))
    out={}
    for line in src.splitlines():
        if line.startswith(r'\addplot[color='):
            sid=label[line.split('color=col')[1][0]]
            v=literal_eval('['+line.split('coordinates {')[1].split('}')[0].strip().replace(') (','),(')+']')
            assert v.pop()==(10000,len(v))
            assert [int(j) for t,j in v]==list(range(1,len(v)+1))
            out[sid]=[ticks(t) for t,j in v]
    assert len(out)==22
    return out
def rawall():
    data={}
    all_,sa,uns=[log25(label) for label in ['ALL','SAT','UNSAT']]
    cols=[]
    for name,x in all_.items():
        assert x==sorted(sa[name]+uns[name])
        cols.append(x+[1000000]*(400-len(x)))
    assert sum(len(v) for v in all_.values())==6676
    data[2025]=cols
    raw=list(csv.DictReader((base/'data/raw/sc2026/scores.csv').open()))
    keys=defaultdict(dict)
    stats=Counter()
    for r in raw:
        if r['solverid'].endswith('[main]'):
            stats[r['status']]+=1
            val=ticks(r['score']); run=ticks(r['runtime'])
            if val<1000000: assert val==run and r['status']==r['vresult']+'-verified'
            else: assert val==1000000 and r['status'] not in ['sat-verified','unsat-verified']
            assert r['instanceid'] not in keys[r['solverid']]
            keys[r['solverid']][r['instanceid']]=val
    ids=sorted(set().union(*keys.values()))
    assert len(ids)==400 and len(keys)==19
    data[2026]=[[keys[n][i] for i in ids] for n in sorted(keys)]
    print('2026',stats)
    for y in (2025,2026):
        x,n,w=profiles.load(y)
        assert list(all_ if y==2025 else sorted(keys))==n
        assert (w.T==__import__('numpy').array(data[y])*10000).all()
        print(y,'exact profile alignment', sum(t==0 for col in data[y] for t in col),'zeros')
    return data
def prep(cols,H,ell):
    s=H//5000
    v={t:0 for col in cols for t in col if t<=H}
    v[30*s]=v[H]=v[ell]=0
    for side,col in enumerate(cols):
        for t in col:
            if t<=H:v[t]+=1-2*side
    d=m=tprev=0
    out={}
    for t,w in sorted(v.items()):
        d+=(t-tprev)*m
        if t>30*s:out[t,1]=d
        d+=t*w
        if t>=30*s:out[t,0]=d
        m+=2*w
        tprev=t
    lists=[sorted((t,2*i+j) for i,t in enumerate(col) if ell<=t<=H) for j,col in enumerate(cols)]
    late=[len(x) for x in lists]
    pub=[]
    for side in range(2):
        factor=1-2*side
        early_pub=max(factor*g for (z,left),g in out.items() if z-left<ell)
        final_pub=factor*d+sum((t-H) for t,_ in lists[side])+sum((ell-t) for t,_ in lists[1-side])
        pub.append((early_pub,final_pub))
    kf=max(0,*map(max,pub));tf=min(max(out.values()),-min(out.values()))
    sf=[(z,l,abs(g),int(g<0)) for (z,l),g in out.items() if abs(g)>kf]
    side=int(d>0)
    kh=max(0,pub[side][0],pub[1-side][1])
    th=min(abs(d),max((1-2*side)*g for (z,l),g in out.items() if z-l<H))
    sh=[(z,l,abs(g),side) for (z,l),g in out.items() if z-l<H and (1-2*side)*g>kh]+[(H,0,abs(d),1-side)]
    return (('Horizon',kh,th,sh,pub[side][0],pub[1-side][1],{k:g for k,g in out.items() if (1-2*side)*g>0 or k==(H,0)}),('Free',kf,tf,sf,*map(max,pub),out)),lists
def optimum(data):
    refs={(r['mode'],*[int(r[k]) for k in ('year','i','j','h')]):r for r in csv.DictReader((base/'results/fold.csv').open())}
    total=Counter();changed=Counter();details=[];changes=[]
    with (work/'cents.csv').open('w') as outfile:
        w=csv.writer(outfile)
        w.writerow('mode year i j h floor count quota path exact depth mintotal oldexact'.split())
        for y in data:
            for i,j in combinations(range(len(data[y])),2):
                cols=(data[y][i],data[y][j])
                doms,late=prep(cols,500000,6001)
                m=sum(map(len,late))
                for mode,floor,top,sites,pa,pb,curve in doms:
                    if floor>=top: continue
                    total[mode,'pairs']+=1
                    certs=[]
                    for flag in (1,2):
                        rows,b,pr=fold.scan_pair(cols,sites,6001,500000,floor,flag)
                        caps=[run((r[2],r[1],b.get(h,[])),bitsets)[0] for h,r in enumerate(rows)]
                        certs.append(caps)
                        if flag==1:
                            first=rows
                            dep=list(fold.complete(rows,b))
                            assert [r[0] for r in dep]==caps
                    for h,r in enumerate(first):
                        if r[0]<=floor:continue
                        key=mode,y,i,j,h
                        total[mode,'thresholds']+=1
                        actual,minimum=certs[0][h],certs[1][h]
                        ref=int(refs.get(key,dict(exact=-1))['exact'])
                        w.writerow([*key,floor,*r[:3],actual,dep[h][2],minimum,ref])
                        if actual*10000!=ref: changed[mode,'ceiling']+=1
                        if actual>minimum:
                            changed[mode,'minimum']+=1
                            changes.append((key,(actual-minimum)/40000))
                    if floor<=40000<top:
                        cost=m-max(h for h,z in enumerate(certs[0]) if z>40000)
                        tailcost=m-max(len(tails(s,curve,late[s],6000,500000,40000)[0]) for s in (0,1))
                        details.append((mode,y,i,j,cost,tailcost))
                if j==len(data[y])-1:print('processed', y,i,total,changed,flush=True)
    print('minimum',len(set(k[:4] for k,g in changes)),max(changes,key=lambda t:t[1]))
    for mode,fn,c in [('Horizon','anchor_reference','exact'),('Free','heldout_exact','free')]:
        ref={(int(r['year']),int(r['i']),int(r['j'])):(int(r[c]),int(r['tails'])) for r in csv.DictReader((base/f'results/{fn}.csv').open())}
        check={(y,i,j):(cost,tails_) for mm,y,i,j,cost,tails_ in details if mm==mode}
        print('1 sec',mode,len(check),sum(c[0] for c in check.values()),sum(c[1] for c in check.values()),sum(c[0]==c[1] for c in check.values()),[(k,v,ref[k]) for k,v in check.items() if ref[k]!=v])
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        fold.build(tmp)
        optimum(rawall())
