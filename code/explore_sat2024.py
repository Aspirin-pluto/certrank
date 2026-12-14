"""SAT 2024 主轨探索：规模、PAR-2、反转对。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import os
import numpy as np

from certrank.sat2023 import Sat2023

MAIN = _CR_ROOT + "/data/raw/sc2024/detailed_main.csv"
META = _CR_ROOT + "/data/raw/sc2024/meta.csv"

d = Sat2023(main_csv=MAIN, meta_csv=META, limit=5000.0)
print(f"实例 {d.n_inst}，求解器 {d.n_solv}")
print("求解器：", d.solvers)
print("家族样例：", d.families()[:8])

# PAR-2（超时计 2H）
par2 = {}
for s in d.solvers:
    t = d.T[:, d.solvers.index(s)]
    par2[s] = float(np.mean(np.where(t >= d.limit, 2 * d.limit, t)))
top = sorted(par2, key=par2.get)[:10]
print("\nPAR-2 前十：")
for s in top:
    solved = int((d.T[:, d.solvers.index(s)] < d.limit).sum())
    print(f"  {s:24s} {par2[s]:8.1f}  解决 {solved}")

# 反转对（前 8 求解器两两）
print("\n前 8 求解器反转对（a=22, H=5000）：")
from certrank.sat2023 import Sat2023 as _S
cands = top[:8]
found = 0
for i in range(len(cands)):
    for j in range(i + 1, len(cands)):
        A, B = cands[i], cands[j]
        tA = d.true_time(A)
        tB = d.true_time(B)
        from certrank.certify import truth_decision
        dec = truth_decision(tA, tB, a=22.0, H=5000.0)
        if dec.kind == "sign_reversal":
            found += 1
            print(f"  {A} vs {B}: L={dec.max_l:+.1f}@h={dec.h_max_l:.0f}  U={dec.min_u:+.1f}@h={dec.h_min_u:.0f}")
print(f"共 {found} 个反转对")
