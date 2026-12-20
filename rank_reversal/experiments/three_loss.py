"""Certify the best score under the three-block restriction using integer bisection."""
import tempfile,csv
from profiles import ROOT,load,S
from tolerance import rows,key
from fragmentation import kernel,solve
from three_blocks import raw

def main():
    data={y:load(y)[2] for y in (2025,2026)}
    direct={key(a):a for a in rows('direct_fixed')}
    two={(*key(a),a['h']):a['two'] for a in rows('flexible')}
    losses=[]
    with tempfile.TemporaryDirectory() as tmp,(ROOT/'audit/three_loss.csv').open('w',newline='') as f:
        opt=kernel(tmp)
        out=csv.writer(f,lineterminator='\n')
        out.writerow('year i j p h k is_minimum exact three loss hidden_ids'.split())
        for a in rows('fragmentation'):
            d=direct[key(a)]; t=data[d['year']][:,[d['A'],d['B']]]; p=a['p']*S
            idx=(*key(a),a['h']); Z=a['exact']; h=a['h']
            selected=d['exact1']==a['k']
            if a['segments']<=3:best=Z;ids=list(map(int,str(a['hidden_ids']).split()))
            else:
                def test(z):return solve(opt,t,p,d['lead_p_us'],d['lead_q_us'],h,z,3)
                lo,hi=two[idx],Z
                while lo<hi:
                    m=(lo+hi+1)//2
                    trial=test(m)
                    if trial is None:hi=m-1
                    else:lo=min(raw(t,p,list(map(int,trial[-1].split()))))
                best=lo
                assert test(best+1) is None and best<Z
                ids=list(map(int,test(best)[-1].split()))
            assert best>=two[idx] and min(raw(t,p,ids))==best and best>400*S
            losses.append((Z-best,idx))
            out.writerow([*idx,a['k'],int(selected),Z,best,Z-best,' '.join(map(str,ids))])
            if len(losses) in (72,1768):
                f.flush()
                print(len(losses),sum(x>0 for x,k in losses),max(losses),max(losses)[0]/400e6,flush=True)
if __name__=='__main__':main()
