"""探索 SAT 2023 主轨：求解器排名 + 反转配对检索。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import sys

sys.path.insert(0, _CR_ROOT + "/code")

from certrank.sat2023 import Sat2023

A_DEPLOY = 1.0  # 部署区间下端（秒）

d = Sat2023()
print(f"实例 {d.n_inst}，求解器 {d.n_solv}，时限 {d.limit}s")
print("\n=== PAR-2 排名（越小越好）===")
for s, p in d.rank_by_par2():
    solved = int(d.solved_mask(s).sum())
    print(f"  {p:9.1f}  solved={solved:3d}/400  {s}")

print("\n=== 前 10 求解器两两配对中的反转 ===")
revs = d.find_reversal_pairs(A_DEPLOY, top_k=10)
print(f"共 {len(revs)} 个反转配对：")
for A, B, dec in revs[:20]:
    print(f"  {A[:30]:32s} vs {B[:30]:32s}  {dec}")
