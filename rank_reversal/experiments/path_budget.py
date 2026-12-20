"""Attribute the equal-budget gain to a feasible Path list or to search."""
import tempfile,csv
from profiles import ROOT,S,H,load
import fold

def read(file):
    with (ROOT/file).open() as f:
        return [{k:int(v) for k,v in row.items()} for row in csv.DictReader(f)]
def key(r):return r['year'],r['i'],r['j'],r.get('preset_s',r.get('p_s',0))
def main():
    rows=read('audit/block_score.csv')
    presets={key(r):r for r in read('results/preset.csv') if r['exact']>=0}
    horizon={key(r):r for r in read('results/horizon_budget.csv')}
    archives={y:load(y)[2] for y in (2025,2026)}
    with tempfile.TemporaryDirectory() as tmp:
        fold.build(tmp)
        for r in rows:
            y,i,j,p=key(r)
            if p:
                z=presets[key(r)]
                cols=[archives[y][:,z[k]].tolist() for k in ['A','B']]
                sites=[(p*S,0,abs(z['gap_p_us']),0),(H,0,sum(cols[0])-sum(cols[1]),1)]
                tb,_,_=fold.scan_pair(cols,sites,60*S+1,H,400*S,0)
                count,quota,path=tb[r['h']][:3]
                assert count>=quota>=r['exact']>=path>400*S
            else:
                z=horizon[key(r)]
                path=z['path']
                assert path<=r['exact']==z['exact']
            r['path']=path
    with (ROOT/'audit/path_budget.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for fixed in [0,1]:
        for selected in [0,1]:
            g=[r for r in rows if bool(r['preset_s'])==fixed and (not selected or r['tails_optimal'])]
            def diff(r):return r['exact']-max(r['path'],r['both_blocks'])
            flips=[r for r in g if r['both_blocks']<=800*S<r['exact']]
            print('fixed',fixed,'Tails optimal only',selected,'n',len(g),'Path beats blocks',sum(r['path']>r['both_blocks'] for r in g),
                  'exact beats Path',sum(r['exact']>r['path'] for r in g),'exact beats both',sum(diff(r)>0 for r in g),'max over both (s)',max(map(diff,g))/(400*S),
                  '2s flips via Path',sum(r['path']>800*S for r in flips),'of',len(flips))
    for r in rows:
        if r['preset_s'] and r['both_blocks']<=800*S<r['exact']:
            print(key(r),[r[k]/(400*S) for k in ['both_blocks','path','exact']])
if __name__=='__main__':main()
