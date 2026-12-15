"""Three competition panels. Use the same in-process experiment for each year."""
import hold,analyse_hold
from audit import *
from live import sha
def configure():
    path=ROOT/'competition_inputs'
    table=read(path/'manifest.csv')
    groups=[]
    for year in [2022,2023,2024]:
        keys,_,W=load(year)
        med=np.median(W,axis=1)
        order=np.argsort(med,kind='stable')[:8]
        entries=[r for r in table if int(r['year'])==year]
        assert len(entries)==8
        for row,i in zip(entries,order):
            assert keys[i]==row['hash'] and float(row['median_s'])==med[i]/S
            assert sha(path/row['file'])==row['sha256']
        groups.append(('sc'+str(year)+'a',[r['file'] for r in entries]))
    hold.DIR=analyse_hold.DIR=path
    hold.batches=lambda:groups
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--host',required=True)
    p.add_argument('--rounds',type=int,default=3)
    a=p.parse_args()
    configure()
    hold.collect(a.out,a.rounds,a.host,False)
    analyse_hold.summarise(a.out,a.out)
