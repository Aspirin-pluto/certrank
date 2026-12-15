"""Evidence verification. With --full, solve every joint instance afresh."""
from joint import *
from census import census
from shared_policy import shared
from timing_analysis import analyse
import hashlib
D=ROOT/'results/long'
def stress():
    rng=np.random.default_rng(237904)
    count=0;coupled=0
    while count<1000:
        n=int(rng.integers(3,10))
        t=rng.integers(1,61,(n,2));c=rng.integers(1,81,(n,2))
        a=int(rng.integers(1,31))
        e=int(rng.integers(0,5))
        if (t>c).sum()>11 or certify_ticks(t,t,a,60,e)!='R':continue
        z=(np.minimum(t,c),np.where(t>c,60,t),t,a,60,e)
        ans=solve(*z)
        assert ans['optimum']==brute_reversal(*z)==exact_reversal(*z)
        assert ans['union']==len(bracket(*z)[2])
        coupled+=bool(ans['kL']*ans['kU'])
        count+=1
    print('Branch and bound, subset enumeration and DP agree on',count,'including',coupled,'coupled',flush=True)

def verify(full):
    if not __debug__:raise RuntimeError("Run without -O")
    meta=json.loads((D/'host/host.json').read_text())
    assert all(hashlib.sha256((ROOT/'data/r3sat120'/f).read_bytes()).hexdigest()==v for f,v in meta['sha256'].items())
    with tempfile.TemporaryDirectory() as folder:
        out=Path(folder)
        analyse(D/'host',out)
        if full:
            stress()
            census(out)
            shared(out)
        for f in out.glob('*.csv'):
            assert read(f)==read(D/f.name),f.name
            print('recomputed',f.name,flush=True)
    census_rows=read(D/'census.csv')
    assert len(census_rows)==2177
    paths=list(sorted(D.glob('joint_*.csv')))
    assert len(paths)==9
    for p in paths:
        mode='high' if 'high' in p.name else 'mixed'
        rows=read(p)
        n,seed=int(rows[0]['n']),int(rows[0]['seed'])
        eps=float(rows[0]['eps'])
        name=f'{n}_{mode}_'+('0.5' if eps else '0')
        expected=[(r['year'],r['i'],r['j']) for r in census_rows if r[name+'_truth']=='R']
        assert [(r['year'],r['i'],r['j']) for r in rows]==expected
        for r in rows:
            y,i,j=[int(r[v]) for v in ('year','i','j')]
            l,u,t=inputs(y,n,i,j,seed,mode=mode)
            e=round(eps*n*S)
            ids=list(map(int,r['witness'].split()))
            assert r['status']=='exact' and int(r['optimum'])==len(set(ids))==len(ids)
            assert (l.ravel()[ids]<u.ravel()[ids]).all() and (l<u).sum()==int(r['m'])
            assert certify_ticks(*reveal(l,u,t,ids),30*S,H,e)=='R'
            assert int(r['lower'])<=len(ids)<=int(r['union'])<=2*len(ids)
            if full:
                new=solve(l,u,t,30*S,H,e,ms=60000)
                for key in ('kL','kU','union','optimum'):assert new[key]==int(r[key]),(p,r['i'],r['j'],key)
        print('verified',p.name,len(rows),flush=True)
    scale=read(D/'scale.csv')
    assert len(scale)==126
    for row in scale:
        y,n,i,j,unit=[int(row[k]) for k in ('year','n','i','j','scale')]
        if row['method']=='dp' and row['status']=='exact':
            partner=next(v for v in scale if v['id']==row['id'][:-2]+'bb')
            assert partner['opt']==row['opt']
            if full:
                vals=inputs(y,n,i,j,scale=unit)
                assert exact_reversal(*vals,30*unit,5000*unit)==int(row['opt'])
    print('Long paper checks passed',flush=True)
if __name__=='__main__':verify('--full' in sys.argv)
