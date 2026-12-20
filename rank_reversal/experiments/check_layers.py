"""Small fixed-quota checks, independent of competition records and thresholds."""
from itertools import combinations,product
from math import gcd
from random import Random
from exchange_layers import exchanges,bitsets,run


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    rng = Random(864)
    tested = 0
    for trial in range(1800):
        groups = []
        sums = []
        step = 0
        for _ in range(1+trial%2):
            n = rng.randrange(2,9)
            k = rng.randrange(1,n)
            v = sorted(rng.randrange(1,12)*(1+trial%3) for _ in range(n))
            groups.append((v,k))
            sums.append({sum(c)-sum(v[:k]) for c in combinations(v,k)})
            step = gcd(step,*(x-v[0] for x in v))
        span = sum(max(z) for z in sums)
        if not span:
            continue
        offsets = {sum(x) for x in product(*sums)}
        for diff in {1,span,rng.randint(1,span)}:
            G,F = 23,23+diff
            q = (diff+step)//(2*step)
            score = lambda x:min(F-x,G+x)
            gold = max(map(score,offsets))
            cap = score(q*step)
            for lower in {G,gold-1,gold}:
                if lower<G:
                    continue
                row = (lower,(F+G)//2,[(cap,groups,step,F,G,span)])
                for alg in (exchanges,bitsets):
                    assert run(row,alg)[0]==gold
                tested += 1
    # Zero-padded three-weight instances from the last-record reduction.
    # These are the normalized loss offsets within the unique critical split.
    for d in (1,7,100,10**30):
        v = [0]*24+[1,2*d,2*d+2]
        branch = (2*d+1,[(v,18)],1,4*d+2,0,4*d+3)
        value,depth,count = exchanges(branch,2*d)
        assert value==2*d+1 and depth==2
    print('PASS exhaustive subset comparisons on',tested,'query instances and four scaled reductions')


if __name__=='__main__':
    main()
