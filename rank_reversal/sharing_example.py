"""Reconstruct the two pairs of prefixes in the 2022 example from stored witnesses."""
from pathlib import Path
import json,sys,csv
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'par2'))
import par2_exact as ex

def run():
    target=(2022,31,34)
    def record(name):
        with (ROOT/'par2/results'/name).open() as f:
            return next(z for z in map(json.loads,f) if (z['year'],z['i'],z['j'])==target)
    restricted=record('continuous.jsonl')
    both=record('witnesses.jsonl')
    z=next(z for z in ex.eligible(ROOT) if z[:3]==target)
    a,b,t,ids,(x,h,fx),(y,g,fy)=ex.prepare(z)
    assert z[3:5]==('ekissat-mab-gb-db','hCaD_V2')
    assert len(ids)==465
    # A prefix is optimal for one sign at this budget. Give lower IDs priority on ties.
    def prefix(rows,sites,sign):
        assert sign.get('budget_den',801)==801
        hit=np.flatnonzero(sites[:,0]*801-sites[:,1]==sign['budget_num'])
        assert len(hit)==1
        i=int(hit[0])
        allowance=int(rows[i,0]); losses=rows[i,1:]
        order=np.argsort(-losses,kind='stable')
        k=int(np.searchsorted(np.cumsum(losses[order]),int(losses.sum())-allowance)+1)
        assert losses[order[k:]].sum()<=allowance<losses[order[k-1:]].sum()
        return sites[i],set(map(int,ids[order[:k]]))
    out={}; lines=[]
    for label,r in [('Separate',restricted),('Free',both['free'])]:
        p,I=prefix(x,h,r['positive']);q,J=prefix(y,g,r['negative'])
        assert I|J==set(r['disclosed']) and len(I|J)==r['k']
        ex.replay(a,b,t,p,q,sorted(I|J),1)
        assert tuple(q)==(67637200,0)
        assert p[1]==1
        stats=[len(I),len(J),len(I&J),len(I|J)]
        out[label]=dict(positive_event_us=int(p[0]),positive_left=True,
            negative_event_us=int(q[0]),negative_left=False,positive=sorted(I),
            negative=sorted(J),shared=sorted(I&J),disclosed=sorted(I|J))
        value=('%0.6f'%(p[0]/ex.S)).rstrip('0')
        lines.append(' & '.join([label,'$'+value+'^-$']+list(map(str,stats)))+r'\\')
    assert out['Separate']['negative']==out['Free']['negative']
    assert set(out['Free']['disclosed'])<set(out['Separate']['disclosed'])
    assert [len(out[s]['shared']) for s in out]==[37,238]
    assert [len(out[s]['positive']) for s in out]==[246,293]
    assert len(out['Free']['negative'])==240
    assert out['Free']['positive_event_us']==both['peak']['positive']['event_us']==4976400000
    assert out['Separate']['positive_event_us']==141653000
    (ROOT/'results/sharing_example.json').write_text(json.dumps(out,indent=1)+'\n')
    (ROOT/'tables/sharing.tex').write_text('\n'.join(lines)+'\n')
    print('Two recorded prefix unions reproduce both optimal lists.')
if __name__=='__main__':run()
