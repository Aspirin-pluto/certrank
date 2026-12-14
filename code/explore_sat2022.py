"""SAT 2022 主轨探索：规模、PAR-2、反转对。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import numpy as np

from certrank.sat2023 import Sat2023
from certrank.certify import REVERSAL

d = Sat2023(
    main_csv=_CR_ROOT + "/data/raw/sc2022/results_main_detailed.csv",
    meta_csv=_CR_ROOT + "/data/raw/sc2022/bench_meta.csv",
    limit=5000.0,
)
print(f"实例 {d.n_inst}，求解器 {d.n_solv}")

par2 = d.par2()
top = sorted(par2, key=par2.get)[:10]
print("\nPAR-2 前十：")
for s in top:
    solved = int((d.T[:, d.solvers.index(s)] < d.limit).sum())
    print(f"  {s:28s} {par2[s]:8.1f}  解决 {solved}")

cands = top[:8]
print("\n前 8 求解器反转对（a=22, H=5000）：")
found = 0
for i in range(len(cands)):
    for j in range(i + 1, len(cands)):
        A, B = cands[i], cands[j]
        dec = d.truth_decision(A, B, 22.0)
        if dec.kind == REVERSAL:
            found += 1
            print(f"  {A} vs {B}: L={dec.max_l:+.1f}@h={dec.h_max_l:.0f}  U={dec.min_u:+.1f}@h={dec.h_min_u:.0f}")
print(f"共 {found} 个反转对")
