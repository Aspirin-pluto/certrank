"""Replay two published scoring cutoffs on a single archived pair, using centiseconds.

No time is assigned to a timeout or memory exhaustion. The only interval experiment
below withholds late numbers retrospectively. Positions in the file start at 0.
"""
import csv, hashlib, json
from decimal import Decimal
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "data/raw/sc2021/r_cloud.csv"
SHA = "49669cc03f4feda46cf4a13b610154d3bab6835ca72464c5ff605dee381612e9"
names = ('slime','pmcompspsmpi')
C, H, N = 100000, 500000, 400

def parse(x):
    if x in ('timeout','memout'):
        return None
    v = Decimal(x) * 100
    assert 0 < v <= H and int(v) == v
    return int(v)

def cost(x,h):
    return x if x is not None and x <= h else 2*h

def score(col,h):
    s = sum(cost(x,h) for x in col)
    return dict(solved=sum(x is not None and x<=h for x in col),
                meanPAR2_s=str(Decimal(s)/(100*N)),total_cs=s)

def main():
    assert hashlib.sha256(PATH.read_bytes()).hexdigest() == SHA
    with PATH.open(newline='') as f: rows=list(csv.DictReader(f))
    assert len(rows)==N and len({row['hash'] for row in rows})==N
    t=[[parse(row[k]) for row in rows] for k in names]
    scores={h:{k:score(col,100*h) for k,col in zip(names,t)} for h in (60,1000,5000)}
    def gap(h):
        return scores[h][names[1]]['total_cs']-scores[h][names[0]]['total_cs']
    assert (gap(60),gap(1000),gap(5000)) == (-83245,2359689,-101165)
    # Sanity check of placement, excluding the non-competing mallobhc and VBS.
    ranked=['mergehordesat','mallob','slime','pmcompspsmpi','pmcomspscommpi','paracooba']
    positions={}
    for h in (1000,5000):
        positions[h]=sorted(ranked,key=lambda k:sum(cost(parse(r[k]),h*100) for r in rows))
        assert positions[h][:2]==['mallob','mergehordesat']
    assert positions[1000][2:4]==list(names) and positions[5000][2:4]==list(reversed(names))

    # Conditional analysis: withhold each numerical entry >1000 s independently.
    # At H, B's guaranteed win is smallest with A early and B late.
    late=[]
    for j,col in enumerate(t):
        for i,x in enumerate(col):
            if x is not None and x>C:
                loss = x-(C+1) if j==0 else H-x
                late.append((loss,2*i+j))
    late.sort()
    assert [sum(ident%2==j for _,ident in late) for j in (0,1)]==[5,24]
    checks={}
    for eps in [0,1]:
        # Largest hidden cardinality follows by taking the sorted smallest losses.
        # The first infeasible cardinality excludes all larger hidden sets.
        slack=-gap(5000)-N*100*eps
        k=0
        while k<len(late) and sum(w for w,_ in late[:k+1]) < slack:
            k+=1
        assert 0<k<len(late)
        keep=[ident for _,ident in late[k:]]
        assert len(keep)==24+eps
        low=sum(w for w,_ in late[:k]);high=low+late[k][0]
        assert low<slack<=high
        # Recompute from actual table, independent of sorted gain sums.
        def worst(hidden,h):
            limits=[C+1,H]
            totals=[sum(cost(limits[j] if 2*i+j in hidden else x,h)
                        for i,x in enumerate(col)) for j,col in enumerate(t)]
            return totals[0]-totals[1]
        assert worst({i for _,i in late[:k]},H)==-gap(5000)-low>N*100*eps
        assert worst({i for _,i in late[:k+1]},H)<=N*100*eps
        assert -gap(60)>N*100*eps and gap(1000)>N*100*eps
        checks[eps]=dict(fixed_records=len(keep),fixed_ids=sorted(keep),
                   total_slack_cs=slack,smallest_k_losses_cs=low,smallest_k_plus_one_losses_cs=high,
                   hidden_k=k,free_records=0,free_witnesses_s=[1000,60])
    print(json.dumps(dict(sha256=SHA, scores=scores,order=positions,late_count=len(late),
                          by_mean_margin=checks),indent=2))
if __name__=='__main__': main()
