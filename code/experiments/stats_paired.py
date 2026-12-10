"""C：配对 bootstrap 显著性。D：并集上界紧性统计。

C 读三数据集看板 CSV，以场景为配对单位，给关键对比的均值差算 95% CI。
D 在 m<=10 的小档案族上穷举精确 k*，统计「并集上界 = 精确值」的比率与偏差。

用法（在 code/ 下）：
    python experiments/stats_paired.py
"""

import csv
import os
import sys

import numpy as np

_CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _CODE)
_RES = os.path.join(_CODE, "results")

BOARDS = [
    ("2022", "real_board_2022_v5.csv"),
    ("2023", "real_board_2023_v4.csv"),
    ("2024", "real_board_2024_v4.csv"),
]


def _read(name):
    path = os.path.join(_RES, name)
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _boot_ci(diff, n_boot=20000, seed=0):
    rng = np.random.default_rng(seed)
    n = len(diff)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = diff[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def run_ci():
    print("== C：配对 bootstrap 95% CI（单位：条数 / 秒）==")
    out = []
    for year, fname in BOARDS:
        rows = _read(fname)
        seeds = [r["seed"] for r in rows]
        for base in ("round_robin", "hard_easy", "hard_hard"):
            for metric in ("cost", "bill"):
                a = np.array([float(r[f"cheapest_{metric}"]) for r in rows])
                b = np.array([float(r[f"{base}_{metric}"]) for r in rows])
                d = a - b
                lo, hi = _boot_ci(d)
                line = (f"{year} cheapest-{base:<12}{metric:<5} "
                        f"均值差 {d.mean():+9.2f}  95%CI [{lo:+9.2f}, {hi:+9.2f}]  "
                        f"{'显著' if (lo > 0 or hi < 0) else '不显著'}")
                print(line)
                out.append({"year": year, "pair": f"cheapest-{base}", "metric": metric,
                            "mean_diff": round(float(d.mean()), 3),
                            "ci_lo": round(lo, 3), "ci_hi": round(hi, 3)})
    with open(os.path.join(_RES, "stats_paired.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print("saved results/stats_paired.csv")


def run_union():
    from certrank.archive import from_complete
    from certrank.certify import REVERSAL, truth_decision
    from certrank.cover import (k_star_reversal_bruteforce, k_star_reversal_lb,
                                k_star_reversal_ub_union)
    from certrank.cover import items_of

    rng = np.random.default_rng(7)
    H, a = 100.0, 1.0
    rows = []
    for _ in range(4000):
        m = int(rng.integers(4, 11))
        grid = np.array([1, 2, 5, 10, 20, 30, 60, 100], dtype=float)
        tA = rng.choice(grid, size=m)
        tB = rng.choice(grid, size=m)
        caps = rng.choice(np.array([5, 10, 20, 30], dtype=float), size=2 * m).reshape(2, m)
        arc = from_complete(tA, tB, caps[0], caps[1], a, H)
        truth = truth_decision(tA, tB, a=a, H=H)
        if truth.kind != REVERSAL:
            continue
        if len(items_of(arc)) > 16:
            continue
        exact = k_star_reversal_bruteforce(arc, tA, tB)
        if exact is None:
            continue
        ub = k_star_reversal_ub_union(arc, tA, tB)
        lb = k_star_reversal_lb(arc, tA, tB)
        if ub is None or lb is None:
            continue
        rows.append({"m": len(items_of(arc)), "exact": exact, "ub": ub, "lb": lb})

    exact_n = len(rows)
    eq = sum(r["ub"] == r["exact"] for r in rows)
    dev = np.array([r["ub"] - r["exact"] for r in rows])
    lb_dev = np.array([r["exact"] - r["lb"] for r in rows])
    print(f"\n== D：并集上界紧性（反转档案，m<=10，{exact_n} 例）==")
    print(f"UB = exact    : {eq}/{exact_n} = {100 * eq / exact_n:.1f}%")
    print(f"UB - exact    : 均值 {dev.mean():.2f}  最大 {dev.max():.0f}  (应为 >=0)")
    print(f"exact - LB    : 均值 {lb_dev.mean():.2f}  最大 {lb_dev.max():.0f}")
    with open(os.path.join(_RES, "union_tightness.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("saved results/union_tightness.csv")


if __name__ == "__main__":
    run_ci()
    run_union()
