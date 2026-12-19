"""Retrospective checkpoint-release certification on SAT Competition main tracks.

Known failure penalties remain fixed at their public score values. Only exact
successful times after a checkpoint are uncertain. Values use integer microseconds.
"""
from itertools import combinations
import json
import numpy as np
import metric_alignment as m

CHECKPOINTS = [60, 300, 600, 1000, 3600]


def reversals(curves):
    out=[]
    for i,j in combinations(range(curves.shape[0]),2):
        d=curves[i]-curves[j]
        if d.max()>0 and d.min()<0: out.append((i,j))
    return out


def endpoint_curves(W, metric, points):
    n,ncol=W.shape
    A=np.sort(W,axis=0)
    P=np.concatenate([np.zeros((1,ncol),dtype=np.int64),np.cumsum(A,axis=0)])
    width=len(points)+(len(points)-1 if metric=='par2' else 0)
    out=np.empty((ncol,width),dtype=np.int64)
    for col in range(ncol):
        idx=np.searchsorted(A[:,col],points,side='right')
        mult=1 if metric=='mean' else 2
        val=P[idx,col]+mult*(n-idx)*points
        if metric=='mean': out[col]=val
        else:
            left_idx=np.searchsorted(A[:,col],points[1:],side='left')
            left=P[left_idx,col]+2*(n-left_idx)*points[1:]
            out[col]=np.concatenate([val,left])
    return out


def main():
    report={'protocol':'retrospective release; known failures fixed; late successes in [c+1us,H]',
            'checkpoints_seconds':CHECKPOINTS,'years':{}}
    totals={metric:{str(c):0 for c in CHECKPOINTS} for metric in ('mean','par2')}
    full_totals={'mean':0,'par2':0}
    for year in m.YEARS:
        _,names,truth=m.load_year(year)
        points_full=m.budget_points(truth)
        full={'mean':m.score_curves(truth,points_full,'mean'),
              'par2':np.concatenate([m.score_curves(truth,points_full,'par2'),
                                     m.score_curves(truth,points_full[1:],'par2','left')],axis=1)}
        rev={metric:reversals(curves) for metric,curves in full.items()}
        yd={'solvers':len(names),'pairs':len(names)*(len(names)-1)//2,
            'full_reversals':{x:len(rev[x]) for x in rev},
            'certified':{x:{} for x in rev}}
        for cs in CHECKPOINTS:
            c=cs*m.S
            late=(truth<=m.H)&(truth>c)
            lo=truth.copy(); hi=truth.copy()
            lo[late]=c+1; hi[late]=m.H
            lo_mean=np.minimum(lo,m.H); hi_mean=np.minimum(hi,m.H)
            points=np.unique(np.concatenate(([m.START,m.H],
                lo_mean[(lo_mean>=m.START)&(lo_mean<=m.H)].ravel(),
                hi_mean[(hi_mean>=m.START)&(hi_mean<=m.H)].ravel())))
            for metric,L,U in (('mean',lo_mean,hi_mean),('par2',lo,hi)):
                low=endpoint_curves(L,metric,points); high=endpoint_curves(U,metric,points)
                count=sum(1 for i,j in rev[metric]
                          if (high[i]-low[j]).min()<0 and (high[j]-low[i]).min()<0)
                yd['certified'][metric][str(cs)]=count
                totals[metric][str(cs)]+=count
        for metric in rev: full_totals[metric]+=len(rev[metric])
        report['years'][str(year)]=yd
    report['totals']={'certified':totals,'full_reversals':full_totals}
    out=m.ROOT/'results'/'release_sweep.json'
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report['totals'],indent=2))

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    main()
