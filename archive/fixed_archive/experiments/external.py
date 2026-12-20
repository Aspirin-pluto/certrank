"""External archival failure semantics and source membership. Never imputes hidden returns."""
from audit import *
from collections import defaultdict
from live import sha

def audit(out):
    out.mkdir(exist_ok=True,parents=True)
    directory=ROOT/'external_cssc'
    assert (directory/'YalSAT-instances.txt').read_bytes()==(directory/'lingeling-instances.txt').read_bytes()
    groups=[];report=[];flagged=[]
    for engine in ('YalSAT','lingeling'):
        data=read(next(directory.glob(engine+'-runs*.csv')))
        g=defaultdict(dict)
        for r in data:
            config=r['Run History Configuration ID'];key=r['Instance ID'],r['Seed']
            assert key not in g[config]
            g[config][key]=r
        groups.append(g)
        bad=0;short=0
        for r in data:
            if r['Run Result']!='TIMEOUT':continue
            c=Decimal(r['Cutoff Time Used'])
            if c<300:short+=1
            if max(Decimal(r['Runtime']),Decimal(r['Wall Clock Time']))<c:
                bad+=1
                flagged.append(dict(engine=engine,run=r['Run Number'],instance=r['Instance ID'],cap=c,
                                   runtime=r['Runtime'],wall=r['Wall Clock Time'],remark=r['Additional Algorithm Run Data']))
        report.append(dict(engine=engine,n=len(data),configs=len(g),tiers=len({Decimal(r['Cutoff Time Used']) for r in data}),
                      labelled_timeout=sum(r['Run Result']=='TIMEOUT' for r in data),both_clocks_short=bad,cap_lt300_timeout=short,
                      crashed=sum(r['Run Result']=='CRASHED' for r in data)))
    save(out,'cssc',report);save(out,'short_timeout',flagged)
    shared=[]
    for (ca,a),(cb,b) in product(groups[0].items(),groups[1].items()):
        keys=sorted(a.keys()&b.keys())
        if not keys:continue
        records=[g[k] for k in keys for g in (a,b)]
        shared.append(dict(YalSAT=ca,lingeling=cb,matched=len(keys),distinct_instances=len(set(k[0] for k in keys)),
                     timeouts=sum(v['Run Result']=='TIMEOUT' for v in records),
                     short_timeouts=sum(v['Run Result']=='TIMEOUT' and Decimal(v['Cutoff Time Used'])<300 for v in records)))
    save(out,'overlaps',shared)
    print(report,len(shared),'overlapping pairs',sum(x['matched']>=20 for x in shared),'with >=20 matches')
    membership=[]
    for y in FILES:
        keys,names,W=load(y)
        med=np.median(W,axis=1)
        source=ROOT/'competition_inputs'/f'main_{y}.uri'
        assert set(keys)=={s.rsplit('/',1)[-1] for s in source.read_text().splitlines()}
        for j,i in enumerate(np.argsort(med,kind='stable')):
            membership.append(dict(year=y,rank=j+1,instance=keys[i],median_par_entry_s=med[i]/S,selected=int(j<8)))
    save(out,'selection',membership)
    for d in [ROOT/'live_inputs',ROOT/'competition_inputs']:
        for r in read(d/'manifest.csv'):assert sha(d/r['file'])==r['sha256']
if __name__=='__main__':audit(Path(sys.argv[1]))
