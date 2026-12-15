"""Exact offline count on actual paused histories. Validate a saved proof without a compiler."""
from joint import *
from hold import START,END
def check(d,out,build=True):
    rows=[]
    previous=read(d/'optima.csv') if not build else []
    for r in read(d/'online.csv'):
        if r['truth']!='R':continue
        case=json.loads((d/(r['id']+'.json')).read_text())
        lo=np.array([min(END,t['first_ns']) for t in case['records']],np.int64).reshape(-1,2)
        hi=lo.copy();hi.ravel()[case['resume_order']]=END
        truth=np.array([t['total_ns'] for t in case['records']],np.int64).reshape(-1,2)
        l,u,z=bracket(lo,hi,truth,START,END)
        if build:
            proof=solve(lo,hi,truth,START,END,0,ms=60000)
            assert proof['status']=='exact'
            k=proof['optimum'];w=proof['witness']
        else:
            old=previous[len(rows)]
            k=int(old['opt']);w=old['witness']
        ids=list(map(int,w.split()))
        assert len(ids)==len(set(ids))==k and set(ids)<=set(case['resume_order'])
        assert certify_ticks(*reveal(lo,hi,truth,ids),START,END)=='R'
        assert max(len(l),len(u))<=k<=min(len(z),len(case['queried']))
        if len(case['resume_order'])<=11:assert k==brute_reversal(lo,hi,truth,START,END)
        rows.append(dict(id=r['id'],family=r['family'],queries=r['bought'],uncertain=r['paused'],kL=len(l),kU=len(u),
                         union=len(z),opt=k,witness=w))
    if rows:save(out,'optima',rows)
    print(d.name,'R',len(rows),'coupled',sum(bool(r['kL']*r['kU']) for r in rows),
          'union suboptimal',sum(r['union']>r['opt'] for r in rows),
          {k:sum(int(r[k]) for r in rows) for k in ['queries','union','opt']})
if __name__=='__main__':check(Path(sys.argv[1]),Path(sys.argv[1]))
