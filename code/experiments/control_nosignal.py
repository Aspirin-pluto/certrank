"""无信号对照组：便宜优先的节省，是否靠跳过「两求解器同值」的无信息实例白赚。

真实反转配对里可能有一部分实例 A、B 用时完全相同（典型是双双超时 tA=tB=5000）。
这些实例对排序没有任何信息（D 恒贡献 0），任何合理策略都不该在它们身上花钱。
本对照要回答：把「有信息」与「无信息」实例分开计费后，便宜优先的节省是否依然成立。

用法（在 code 目录下）：
    python experiments/control_nosignal.py --scenarios 20 --inst_seed 0 \
        --out results/control_nosignal.csv
"""

import argparse
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from certrank import (  # noqa: E402
    policy_cheapest,
    policy_oracle,
    policy_random,
    policy_widest,
    run,
    truth_decision,
)
from certrank.cover import items_of  # noqa: E402
from certrank.sat2023 import Sat2023  # noqa: E402

POLICIES = {"random": policy_random, "widest": policy_widest,
            "cheapest": policy_cheapest, "oracle_cnt": policy_oracle}


def _spend_split(arc, tA, tB, bought):
    """把已购记录按实例是否有信息拆成两笔计费。"""
    n = arc.n
    tA = np.asarray(tA, dtype=float)
    tB = np.asarray(tB, dtype=float)
    sig = 0.0
    nosig = 0.0
    for it in bought:
        cost = float(arc.lo(it.solver)[it.i])
        if np.isclose(tA[it.i], tB[it.i]):
            nosig += cost
        else:
            sig += cost
    return sig, nosig


_CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../code
_DATA = os.path.join(_CODE, "..", "data", "raw")                       # .../data/raw


def _load(year):
    if year == "2023":
        return Sat2023()
    if year == "2022":
        return Sat2023(
            main_csv=os.path.join(_DATA, "sc2022", "results_main_detailed.csv"),
            meta_csv=os.path.join(_DATA, "sc2022", "bench_meta.csv"),
            limit=5000.0,
        )
    if year == "2024":
        return Sat2023(
            main_csv=os.path.join(_DATA, "sc2024", "detailed_main.csv"),
            meta_csv=os.path.join(_DATA, "sc2024", "meta.csv"),
            limit=5000.0,
        )
    raise ValueError(f"未知年份 {year}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", default="2023", choices=["2022", "2023", "2024"])
    ap.add_argument("--A", default="SBVA-sbva_cadical")
    ap.add_argument("--B", default="Kissat_MAB_prop")
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--scenarios", type=int, default=20)
    ap.add_argument("--inst_seed", type=int, default=0)
    ap.add_argument("--seed0", type=int, default=0)
    ap.add_argument("--tiers", type=float, nargs="+", default=[10, 60, 600, 3600])
    ap.add_argument("--a", type=float, default=1.0)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    if args.out is None:
        args.out = f"results/control_nosignal_{args.year}.csv"

    d = _load(args.year)
    assert args.A in d.solvers, f"未知求解器 {args.A}（{args.year}）"
    assert args.B in d.solvers, f"未知求解器 {args.B}（{args.year}）"
    idx = np.random.default_rng(args.inst_seed).choice(d.n_inst, args.n, replace=False)
    tA_full = d.true_time(args.A)[idx]
    tB_full = d.true_time(args.B)[idx]
    signal = ~np.isclose(tA_full, tB_full)
    both_timeout = (tA_full == d.limit) & (tB_full == d.limit)
    n_sig = int(signal.sum())
    n_nosig = args.n - n_sig
    n_bt = int(both_timeout.sum())
    print(f"固定子采样 n={args.n}：有信息实例 {n_sig}，无信息 {n_nosig}"
          f"（其中双超时 {n_bt}）")

    tiers = np.asarray(args.tiers, dtype=float)
    rows = []
    for k in range(args.scenarios):
        rng = np.random.default_rng(args.seed0 + k)
        capsA = rng.choice(tiers, size=args.n)
        capsB = rng.choice(tiers, size=args.n)
        arc, tA, tB = d.make_archive(args.A, args.B, capsA, capsB, args.a, idx=idx)
        truth = truth_decision(tA, tB, arc.a, arc.H)

        # 全量计费拆分
        total_sig = total_nosig = 0.0
        for it in items_of(arc):
            cost = float(arc.lo(it.solver)[it.i])
            if np.isclose(tA[it.i], tB[it.i]):
                total_nosig += cost
            else:
                total_sig += cost

        row = {"seed": args.seed0 + k, "truth": truth.kind,
               "n_sig": n_sig, "n_nosig": n_nosig,
               "replay_sig": total_sig, "replay_nosig": total_nosig}
        for name, pol in POLICIES.items():
            res = run(pol, arc, tA, tB, seed=args.seed0 + k)
            sig, nosig = _spend_split(arc, tA, tB, res.bought)
            row[f"{name}_cost"] = res.cost
            row[f"{name}_bill_sig"] = sig
            row[f"{name}_bill_nosig"] = nosig
            row[f"{name}_err"] = int(bool(res.truth) and res.decision.kind != res.truth.kind)
        rows.append(row)

    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # 汇总
    print(f"\n{'策略':<11}{'平均条数':>8}{'总花费':>10}"
          f"{'有信息花费':>10}{'有信息节省':>10}{'无信息花费':>10}{'错误':>5}")
    for name in POLICIES:
        costs = [r[f"{name}_cost"] for r in rows]
        bill_sig = [r[f"{name}_bill_sig"] for r in rows]
        bill_nosig = [r[f"{name}_bill_nosig"] for r in rows]
        replay_sig = [r["replay_sig"] for r in rows]
        err = sum(r[f"{name}_err"] for r in rows)
        save_sig = 1 - float(np.mean(bill_sig)) / float(np.mean(replay_sig))
        print(f"{name:<11}{np.mean(costs):>8.2f}{np.mean(bill_sig) + np.mean(bill_nosig):>10.1f}"
              f"{np.mean(bill_sig):>10.1f}{save_sig:>10.1%}{np.mean(bill_nosig):>10.1f}{err:>5d}")

    rsig = float(np.mean([r["replay_sig"] for r in rows]))
    rnosig = float(np.mean([r["replay_nosig"] for r in rows]))
    print(f"\n全重跑预算拆分：有信息 {rsig:.0f}s / 无信息 {rnosig:.0f}s"
          f"（无信息占 {rnosig / (rsig + rnosig):.1%}）")
    print(f"写盘 {out}")


if __name__ == "__main__":
    main()
