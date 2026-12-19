"""Envelope census on the five release checkpoints from release_sweep.py."""
from pathlib import Path
import csv
import numpy as np
from par2_exact import S, H, curves, eligible, release, knots
ROOT=Path(__file__).resolve().parents[1]

def main():
    rows=[]
    for eps in (0,1):
        pairs=list(eligible(ROOT,epsilon=eps))
        for c in (60,300,600,1000,3600):
            tab=[0,0,0]
            for *_,t in pairs:
                l,u=release(t,c*S)
                h=knots(l,u)
                fast,slow=curves(l,h,'par2'),curves(u,h,'par2')
                tab[sum(int((fast[1-i]-slow[i]).max()>len(t)*S*eps)for i in (0,1))]+=1
            rows.append([eps,c,len(pairs),*tab])
    with (ROOT/'results'/'checkpoints.csv').open('w',newline='') as f:
        csv.writer(f).writerows([['epsilon','checkpoint','pairs','neither','one','both']]+rows)
    print(rows)
if __name__=='__main__':main()
