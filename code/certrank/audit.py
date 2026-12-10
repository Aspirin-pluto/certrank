"""板块 6：旧结论审计（把"表面断言""真值结论""只看两端"分开数）。

审计第 4 节的 304/56/15 都来自同一套数法，这里写成可复算函数。对完整档案
（tA,tB 已知）有 L=U=D，于是三个口径都能直接用 D(h) 的符号描述：

* 表面断言：把旧限时当成完成时间，D_cap 在整段预算上恒正；
* 真值反转：D 在折点集合上既有正又有负（正负两个见证）；
* 两端漏判：真值反转，但只在 h ∈ {a, H} 两端取点时看不出反转。

注意这里不预设"A 是赢家"：只数符号，正负对称。
"""

import numpy as np

from .archive import from_complete
from .certify import d_lower


def cap_times(arc):
    """错误做法：把截断记录按旧限时（区间下端）计成完成时间。"""
    return arc.A_lo.copy(), arc.B_lo.copy()


def _profile(arc, hs):
    return np.array([float(d_lower(arc, h)) for h in hs])


def _reversal(v, eps):
    return bool(v.max() > eps and v.min() < -eps)


def audit_counts(pairs, eps=1e-9):
    """pairs: 迭代 (interval_archive, tA, tB)，返回审计口径计数。"""
    out = {"n": 0, "surface_win": 0, "truth_win": 0, "truth_reversal": 0,
           "endpoint_miss": 0, "endpoint_reversal_found": 0}
    for arc, tA, tB in pairs:
        out["n"] += 1
        ta, tb = cap_times(arc)
        surf = from_complete(ta, tb, ta, tb, arc.a, arc.H)

        full = from_complete(np.asarray(tA, float), np.asarray(tB, float),
                             np.asarray(tA, float), np.asarray(tB, float),
                             arc.a, arc.H)
        hs = full.fold_points()
        vf = _profile(full, hs)
        vs = _profile(surf, hs)

        if vs.min() > eps:
            out["surface_win"] += 1
        if vf.min() > eps:
            out["truth_win"] += 1
        if _reversal(vf, eps):
            out["truth_reversal"] += 1
            ends = _profile(full, [arc.a, arc.H])
            if _reversal(ends, eps):
                out["endpoint_reversal_found"] += 1
            else:
                out["endpoint_miss"] += 1
    return out
