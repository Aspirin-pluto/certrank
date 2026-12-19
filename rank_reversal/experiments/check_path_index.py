"""Check indexed states, swaps and intersections on short sorted lists with ties."""
from itertools import combinations_with_replacement
from path_caps import ids

def permutations():
    tests=0
    for n in range(1,8):
        for x in combinations_with_replacement(range(5),n):
            seq=list(range(n))
            for k in range(n+1):
                prev=None
                for t in range(k*(n-k)+1):
                    pick=ids(seq,k,t)
                    assert len(pick)==k and pick==sorted(set(pick))
                    if t==0:assert pick==seq[:k]
                    if t==k*(n-k):assert pick==seq[n-k:]
                    if prev is not None:
                        left=set(prev)-set(pick)
                        right=set(pick)-set(prev)
                        assert len(left)==len(right)==1
                        assert left.pop()+1==right.pop()
                        assert sum(x[i] for i in prev)<=sum(x[i] for i in pick)
                        cross=sorted(set(pick).intersection(prev))
                        assert any(cross==ids(seq,k-1,j) for j in range((k-1)*(n-k+1)+1))
                    prev=pick
                    tests+=1
    return tests


if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    print('PASS path indexing, adjacency, monotonicity and intersections:',permutations(),'states.')
