"""Independent consistency checks for the retrospective release sweep."""
import json
from pathlib import Path

import numpy as np

import metric_alignment as m
import release_sweep as r


def main():
    ref=json.loads((m.ROOT/'results'/'release_sweep.json').read_text(encoding='utf-8'))
    expected={'mean':{'60':312,'300':803,'600':943,'1000':1026,'3600':1170},
              'par2':{'60':578,'300':1053,'600':1223,'1000':1281,'3600':1388}}
    assert ref['totals']['certified']==expected
    for year in m.YEARS:
        _,names,truth=m.load_year(year)
        points_full=m.budget_points(truth)
        full={'mean':m.score_curves(truth,points_full,'mean'),
              'par2':np.concatenate([m.score_curves(truth,points_full,'par2'),
                 m.score_curves(truth,points_full[1:],'par2','left')],axis=1)}
        rev={metric:r.reversals(curves) for metric,curves in full.items()}
        assert {metric:len(pairs) for metric,pairs in rev.items()}==ref['years'][str(year)]['full_reversals']
        prev={'mean':0,'par2':0}
        for cs in r.CHECKPOINTS:
            c=cs*m.S; late=(truth<=m.H)&(truth>c)
            lo=truth.copy(); hi=truth.copy(); lo[late]=c+1; hi[late]=m.H
            lm=np.minimum(lo,m.H); hm=np.minimum(hi,m.H)
            pts=np.unique(np.concatenate(([m.START,m.H],lm[(lm>=m.START)&(lm<=m.H)].ravel(),hm[(hm>=m.START)&(hm<=m.H)].ravel())))
            for metric,L,U in (('mean',lm,hm),('par2',lo,hi)):
                low=r.endpoint_curves(L,metric,pts); high=r.endpoint_curves(U,metric,pts)
                got=sum((high[i]-low[j]).min()<0 and (high[j]-low[i]).min()<0 for i,j in rev[metric])
                assert got==ref['years'][str(year)]['certified'][metric][str(cs)]
                assert prev[metric]<=got<=len(rev[metric])
                prev[metric]=got
    print('release sweep totals and all year-level nested counts verified')

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    main()
