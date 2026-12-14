import unittest
import numpy as np
from itertools import product
from certrank import (Archive,certify,UNDECIDED,k_star,k_star_reversal_ub_union,
                      k_star_reversal_lb)
from certrank.ticks import (bands,certify_ticks,exact_reversal,brute_reversal,
                            bracket,reduce_subset)


class Ticks(unittest.TestCase):
    def test_fractional_left_endpoint(self):
        arc=Archive([1],[1],[2],[2],1.0000000008,3)
        self.assertEqual(certify(arc,1e-9).kind,UNDECIDED)
        self.assertIn(arc.a,arc.fold_points())

    def test_strict_union(self):
        arc=Archive([2]*4,[2]*4,[1,2,2,2],[1,2,4,4],2,4)
        self.assertEqual(k_star_reversal_ub_union(arc,[2]*4,[1,2,3.5,3],.125),2)

    def test_strict_witness(self):
        arc=Archive([1,1,10,10],[1,1,10,10],[2,2,3,3],[10,2,3,3],2,10)
        for f in (k_star_reversal_lb,k_star_reversal_ub_union):
            self.assertEqual(f(arc,[1,1,10,10],[3,2,3,3],.5),1)

    def test_B_wins(self):
        self.assertEqual(k_star(Archive([2],[10],[2],[2],3,10),[8],[2]),1)

    def test_reject_malformed(self):
        t=np.array([[1,4]])
        for args in [(t,t,1,3),(t,t,0,4),(t,t,1,4,-1),(t,t,1,2**63)]:
            with self.assertRaises(ValueError):certify_ticks(*args)

    def test_every_corner(self):
        # all two-row archives on a three-tick alphabet
        intervals=[(x,y) for x in (1,2,3) for y in range(x,4)]
        for entries in product(intervals,repeat=4):
            l,u=np.array(entries).T.reshape(2,2,2)
            h,L,U=bands(l,u,1,3)
            ds=[]
            for v in product(*entries):
                t=np.array(v).reshape(2,2)
                ds.append([np.diff(np.minimum(t,b),axis=1).sum() for b in h])
            np.testing.assert_array_equal(L,np.min(ds,axis=0))
            np.testing.assert_array_equal(U,np.max(ds,axis=0))

    def test_tightness(self):
        z=reduce_subset([1,2,3],2,4)
        self.assertEqual(exact_reversal(*z),1)
        self.assertEqual(len(bracket(*z)[2]),2)

    def test_nonuniform_price(self):
        z=reduce_subset([1,2,3],2,4)
        c=np.ones_like(z[0])
        c[1,0]=4
        self.assertEqual(exact_reversal(*z,prices=c),2)

    def test_fractional_epsilon(self):
        z=reduce_subset([1,2,3],2,4)
        for e in [0,.5,1,3,6,10]:
            self.assertEqual(exact_reversal(*z,e),brute_reversal(*z,e))

    def test_hidden_item(self):
        for n in [2,5,12]:
            t=np.array([[8*n,6*n]]+[[8*n,8*n+1]]*n)
            t[n,1]=12*n
            l,u=t.copy(),t.copy()
            l[1:,1],u[1:,1]=8*n,12*n
            for j in range(1,n+1):
                self.assertEqual(certify_ticks(l,u,8*n,12*n),'?')
                l[j,1]=u[j,1]=t[j,1]
            self.assertEqual(certify_ticks(l,u,8*n,12*n),'R')

    def test_disclosed_tie(self):
        t=np.array([[1,2],[2,1]])
        self.assertEqual(certify_ticks(t,t,1,2),'?')
        self.assertTrue(np.isinf(exact_reversal(t,t,t,1,2)))


    def test_integer_threshold(self):
        l=np.array([[2,4],[4,4],[4,6]])
        u=np.array([[2,4],[8,4],[8,6]])
        self.assertEqual(certify_ticks(l,u,3,8),'?')
        for v,kind in [(4,'A'),(6,'?'),(8,'R')]:
            a,b=l.copy(),u.copy()
            a[1,0]=b[1,0]=v
            self.assertEqual(certify_ticks(a,b,3,8),'?')
            a[2,0]=b[2,0]=v
            self.assertEqual(certify_ticks(a,b,3,8),kind)

    def test_reject_fractional_prices(self):
        z=reduce_subset([1,2,3],2,4)
        with self.assertRaises(ValueError):
            exact_reversal(*z,prices=np.ones_like(z[0])*0.5)

    def test_zero_prices(self):
        z=reduce_subset([1,2,3],2,4)
        self.assertEqual(exact_reversal(*z,prices=np.zeros_like(z[0])),0)
