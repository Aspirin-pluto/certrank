"""Join by solver key. Check restrictions and characterise archived witnesses."""
from pathlib import Path
import csv,json,sys
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'par2'))
from check_witnesses import C,H,DEN,read

def key(row):
    return tuple(int(row[x]) for x in ('year','i','j'))

def table(name):
    with (root/'results'/(name+'.csv')).open() as f:
        return {key(row): row for row in csv.DictReader(f)}

W,T,L,P=map(table,['window_round','tails','last_record','prefix_sweep'])
with (root/'results/one_anchor.jsonl').open() as f:
    M={key(r):r for r in map(json.loads,f)}
assert M.keys()==P.keys()==L.keys()==T.keys() and len(T)==280
rows=[]
for k,names,cols in read(root):
    if k not in T:continue
    w,t,l,z=W[k],T[k],L[k],P[k]
    record=dict(zip(('year','i','j'),k))
    r,cheap,sw,free=map(lambda field:int(z[field]),('reuse','cheap','sweep','free'))
    an=M[k]['anchor']
    tails=int(t['tails'])
    assert free<=sw<=cheap<=r and free<=an<=cheap and free<=tails
    assert free==int(l['free'])==int(t['free']) and r==int(w['reuse'])
    record.update(reuse=r,cheap=cheap,anchor=an,sweep=sw,tails=tails,best=min(tails,r),
                  rounded=int(w['rounded']),free=free,ceiling=int(l['ceiling']))
    p,q=[int(w['reuse_'+x+'801']) for x in ['p','q']]
    ds=set(map(int,w['reuse_ids'].split()))
    assert len(ds)==r
    hidden=[(s,a) for s,col in enumerate(cols) for i,a in enumerate(col)
            if C<a<=H and 2*i+s not in ds]
    assert len(hidden)==int(t['m'])-r
    mid=sum(s==int(p>q) and min(p,q)<a*DEN<=max(p,q) for s,a in hidden)
    record.update(reuse_hidden=len(hidden),reuse_middle=mid,
                  reuse_later=sum(s!=int(p>q) for s,a in hidden))
    rows.append(record)
assert len(rows)==280
with (root/'results/compare.csv').open('w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=rows[0])
    wr.writeheader();wr.writerows(rows)
with (root/'tables/reuse.tex').open('w') as f:
    for col,title in [('reuse','Reuse'),('cheap','Best ties'),('anchor','Anchor'),('sweep','Sweep'),
                      ('tails','Tails'),('best','Better of Reuse and Tails'),('rounded','Round'),('free','Free')]:
        x=[z[col]-z['free'] for z in rows]
        total=sum(z[col] for z in rows)
        fmt=lambda n:format(n,',').replace(',',r'\,')
        print(title,fmt(total),fmt(sum(x)),x.count(0),max(x),sep=' & ',end=r'\\'+'\n',file=f)
        print(title,total,Counter(x),'tight LP',sum(z['ceiling']==z[col] for z in rows))
print('Anchor and Sweep both optimal, only Anchor, only Sweep or neither',
      Counter((z['anchor']==z['free'],z['sweep']==z['free']) for z in rows))
print('Reuse hidden, middle, later winner',*(sum(z[a] for z in rows)
      for a in ('reuse_hidden','reuse_middle','reuse_later')))
assert sum(r['reuse_middle'] for r in rows)==35660
assert sum(r['sweep']-r['free'] for r in rows)==26
assert sum(r['anchor']>r['free'] for r in rows)==117
assert sum(r['cheap']<r['reuse'] for r in rows)==2
