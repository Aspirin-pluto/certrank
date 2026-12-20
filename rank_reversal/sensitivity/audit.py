from precision import *
import json
data=rawall()
ids={}
for y,path,sel in [(2021,'r_main.csv',slice(3,None)),(2022,'main-seq.csv',slice(4,None)),(2023,'results_main_detailed.csv',slice(1,-1)),(2024,'detailed_main.csv',slice(1,-1))]:
    h,*rows=list(csv.reader((base/f'data/raw/sc{y}/{path}').open()))
    ids[y]=[r[0] for r in rows]
    assert len(ids[y])==len(set(ids[y]))==400
    names=[n for n in h[sel] if n!='CaDiCaL_Stability_HC']
    def loss(d):
        if d in ('timeout','unverified'): return 10**10
        z=Decimal(d)*10**6;assert int(z)==z and (0<z<=5000*10**6 or z==10**10)
        return int(z)
    data[y]=[[loss(r[h.index(n)]) for r in rows] for n in names]
    uu,n,mat=profiles.load(y)
    assert n==names and ids[y]==uu and mat.T.tolist()==data[y]
    print(y,len(names),sum(t<=5000*10**6 for col in data[y] for t in col))
for y,path in [(2025,'SC2025.uri'),(2026,'track_main_2026.uri')]:
    ids[y]=sorted([r.split('/')[-1] for r in (base/f'data/raw/sc{y}/{path}').read_text().splitlines() if r.strip()])
    assert len(set(ids[y]))==len(ids[y])==400
    data[y]=[[v*10000 for v in col] for col in data[y]]
assert ids[2026]==profiles.load(2026)[0]
dev=set().union(*(ids[y] for y in range(2021,2025)))
print('overlap',len(dev),len(dev&set(ids[2025])),len(dev&set(ids[2026])),len(set(ids[2025])&set(ids[2026])))
new=set(ids[2026])-dev-set(ids[2025]);assert len(new)==340
data[20260]=[[v for v,key in zip(col,ids[2026]) if key in new]for col in data[2026]]
assert data[20260]==profiles.load(20260)[2].T.tolist()
def replay(rec,cols):
    if 'same_as' in rec: return
    den=801
    z=rec['disclosed']
    m=set(2*i+j for j,col in enumerate(cols) for i,t in enumerate(col) if 60*10**6<t<=5000*10**6)
    assert len(z)==len(set(z))==rec.get('k',len(z)) and set(z)<=m
    h=m-set(z)
    for winner,k in enumerate(['positive','negative']):
        event=rec[k]
        z=event['budget_num'];assert 30*10**6*den<=z<=5000*10**6*den
        d=0
        for j,col in enumerate(cols):
            def cost(i,t):
                if 2*i+j in h:t=5000*10**6 if winner==j else 60*10**6+1
                return t*den if t*den<=z else 2*z
            d+=(-1 if winner==j else +1)*sum(cost(i,t) for i,t in enumerate(col))
        assert event['gap_sum_num']==d>len(cols[0])*10**6*den
cnt=Counter()
for filename,roles,where in [('witnesses',['free','peak'],'par2/'),('anchor_reference',['exact','peak','tails'],''),('heldout_witnesses',['free','peak'],''),('heldout_filtered',[None],'')]:
    for line in (base/f'{where}results/{filename}.jsonl').open():
        r=json.loads(line)
        y,i,j=(r[k] for k in ('year','i','j'))
        if filename=='anchor_reference': i,j=r['A'],r['B']
        for k in roles:
            replay(r if k is None else r[k],(data[y][i],data[y][j]))
            cnt[filename]+=1
print('direct witness replays',cnt)
C,H=60000000,5000000000
ref={(int(r['year']),int(r['i']),int(r['j'])):r for r in csv.DictReader((base/'results/domains.csv').open())}
cnt=Counter()
for y,all_ in sorted(data.items()):
    for i,j in combinations(range(len(all_)),2):
        key=y,i,j
        r=ref.pop(key)
        cols=all_[i],all_[j]
        domains,late=prep(cols,H,C+1)
        mode,f,t,sites,pa,pb,curve=domains[1]
        assert int(r['F60'])==f and int(r['P60'])==min(pa,pb) and int(r['R'])==t
        for mm,ff,tt,_,pp,qq,_ in domains:
            if tt>ff:cnt[y,mm,'domains']+=1
            if tt>len(cols[0])*10**6:cnt[y,mm,'reversal']+=1
            if tt>len(cols[0])*10**6>=ff:cnt[y,mm,'joint']+=1
            if tt>0:cnt[y,mm,'zero']+=1
    print(y, 'F/H (domains,rev,joint,zero)',[tuple(cnt[y,m,p] for p in ('domains','reversal','joint','zero')) for m in ['Free','Horizon']])
assert not ref
