import os
import shutil
import unittest
import uuid

import numpy as np

from certrank import Archive, complete_to_archive
from certrank.ingest import archive_from_csv, read_rows, rows_to_arrays, write_template


class TestIngest(unittest.TestCase):
    def setUp(self):
        # 沙箱只允许写工作区，测试临时目录放在 code/_tmp 下
        base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_tmp")
        os.makedirs(base, exist_ok=True)
        # 注意：mkdtemp 生成的目录 ACL 会被沙箱拒绝写入，这里用 os.makedirs
        self.tmp = os.path.join(base, "t" + uuid.uuid4().hex[:8])
        os.makedirs(self.tmp, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _path(self, name):
        return os.path.join(self.tmp, name)

    def test_template_roundtrip(self):
        p = self._path("t.csv")
        write_template(p, n=8, H=5000.0, seed=2)
        arc, inst, solvers = archive_from_csv(p, a=1000.0, H=5000.0)
        self.assertEqual(arc.n, 8)
        self.assertEqual(len(solvers), 2)
        # 所有截断记录的区间都应是 [cap, H]
        for s in ("A", "B"):
            hi = arc.hi(s)
            lo = arc.lo(s)
            cens = hi > lo
            self.assertTrue(np.all(hi[cens] == 5000.0))
            self.assertTrue(np.all(lo[cens] < 5000.0))

    def test_aliases_and_status(self):
        p = self._path("alias.csv")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("Instance,Solver,Runtime,Limit,Status\n")
            fh.write("a,alpha,10,100,SAT\n")
            fh.write("a,beta,120,100,TIMEOUT\n")
            fh.write("b,alpha,30,100,SAT\n")
            fh.write("b,beta,40,100,SAT\n")
        arc, inst, solvers = archive_from_csv(p, a=5.0, H=100.0)
        self.assertEqual(solvers, ["alpha", "beta"])
        # a 上 beta 截断为 [100,100]? 用时 120 > 上限，记 H
        self.assertEqual(arc.hi("B")[0], 100.0)
        self.assertEqual(arc.lo("B")[0], 100.0)
        self.assertEqual(arc.A_lo[0], 10.0)

    def test_missing_column_raises(self):
        p = self._path("bad.csv")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("instance,solver\n")
            fh.write("a,x\n")
        with self.assertRaises(ValueError):
            read_rows(p)

    def test_missing_solver_raises(self):
        p = self._path("one.csv")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("instance,solver,time\n")
            fh.write("a,x,1\n")
        with self.assertRaises(ValueError):
            archive_from_csv(p, a=0.5, H=10.0)

    def test_complete_archive_agrees_with_from_complete(self):
        tA = np.array([1.0, 2.0, 3.0])
        tB = np.array([2.0, 3.0, 4.0])
        p = self._path("c.csv")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("instance,solver,time,cap,solved\n")
            for i in range(3):
                fh.write(f"i{i},A,{tA[i]},10,1\n")
                fh.write(f"i{i},B,{tB[i]},10,1\n")
        arc, _, _ = archive_from_csv(p, a=0.5, H=10.0)
        ref = complete_to_archive(tA, tB, 0.5, 10.0)
        self.assertTrue(np.allclose(arc.A_lo, ref.A_lo))
        self.assertTrue(np.allclose(arc.B_hi, ref.B_hi))


if __name__ == "__main__":
    unittest.main()
