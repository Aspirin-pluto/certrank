"""调试：反转贪心为何返回 None。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from certrank import k_star_reversal_lb, k_star_reversal, truth_decision
from certrank.cover import items_of, reversal_gaps, _deficit, _reversal_ok, _augmented_fold_points
from certrank.sat2023 import Sat2023

d = Sat2023(main_csv=_CR_ROOT + "/data/raw/sc2022/results_main_detailed.csv",
            meta_csv=_CR_ROOT + "/data/raw/sc2022/bench_meta.csv", limit=5000.0)
A, B = "Kissat_MAB-HyWalk", "kissat_pre"
idx = np.random.default_rng(0).choice(d.n_inst, 80, replace=False)
rng = np.random.default_rng(0)
capsA = rng.choice([10.,60.,600.,3600.], size=80)
capsB = rng.choice([10.,60.,600.,3600.], size=80)
arc, tA, tB = d.make_archive(A, B, capsA, capsB, 1.0, idx=idx)

truth = truth_decision(tA, tB, arc.a, arc.H)
print("truth:", truth.kind)
print("LB:", k_star_reversal_lb(arc, tA, tB))
a0, b0 = reversal_gaps(arc, tA=tA, tB=tB)
print(f"start gaps a={a0:.6f} b={b0:.6f}, ok={_reversal_ok(arc,1e-9,tA,tB)}")
print("fold pts count:", len(_augmented_fold_points(arc, tA, tB)))
print("n items:", len(items_of(arc)))

# 定位 min U 的 argmin，并检验单个 reveal 是否改变它
from certrank.certify import d_upper
F = _augmented_fold_points(arc, tA, tB)
U = np.array([d_upper(arc, h) for h in F])
j = int(np.argmin(U))
hstar = float(F[j])
print(f"min U = {U[j]:.6f} at h*={hstar:.3f}")

# 每个 censored 记录在 h* 上的 U 贡献（reveal 后变化）
its = items_of(arc)
for it in its[:8]:
    t = min(float((tA if it.solver == "A" else tB)[it.i]), arc.H)
    cur2 = arc.reveal(it.i, it.solver, t)
    du = d_upper(cur2, hstar) - d_upper(arc, hstar)
    print(f"  item ({it.i},{it.solver}) cap={it.cap:.0f} t={t:.1f} -> ΔU(h*)={du:+.6f}")

# 找能让 U(h*) 下降的记录
best = None; bestdu = 0
for it in its:
    t = min(float((tA if it.solver == "A" else tB)[it.i]), arc.H)
    du = d_upper(arc.reveal(it.i, it.solver, t), hstar) - d_upper(arc, hstar)
    if du < bestdu:
        best, bestdu = it, du
print(f"max ΔU(h*) decrease: {bestdu:+.6f} via {best}")

# 手动贪心前 6 步
cur = arc.copy()
for step in range(6):
    its = items_of(cur)
    a0, b0 = reversal_gaps(cur, tA=tA, tB=tB)
    d0 = _deficit(a0, b0)
    best, best_red = None, 0.0
    reds = []
    for it in its:
        t = min(float((tA if it.solver == "A" else tB)[it.i]), cur.H)
        a, b = reversal_gaps(cur.reveal(it.i, it.solver, t), tA=tA, tB=tB)
        red = d0 - _deficit(a, b)
        reds.append(red)
    reds = np.array(reds)
    print(f"step {step}: a0={a0:.4f} b0={b0:.4f} deficit={d0:.4f} "
          f"max_red={reds.max():.6f} n_pos={(reds>0).sum()}/{len(its)}")
    j = int(np.argmax(reds))
    it = its[j]
    t = min(float((tA if it.solver == "A" else tB)[it.i]), cur.H)
    cur = cur.reveal(it.i, it.solver, t)
    print(f"   reveal ({it.i},{it.solver}) cap={it.cap:.0f} t={t:.0f} -> ok={_reversal_ok(cur,1e-9,tA,tB)}")
print("greedy result:", k_star_reversal(arc, tA, tB))
