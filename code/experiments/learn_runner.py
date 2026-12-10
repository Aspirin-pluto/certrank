"""学习型策略（实例级特征）在真实反转配对上的评估。

用训练场景（同实例、不同旧限时档位）学「揭示某条记录的期望缺口缩减」价值表，
再在留出测试场景上与盲策略（随机/最宽/便宜）及事后最优对照（oracle）比较。

用法（在 code 目录下）：
    python experiments/learn_runner.py --train 30 --test 20 --inst_seed 0 \
        --out results/learn_board.csv
"""

import argparse
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from certrank import (  # noqa: E402
    REVERSAL,
    UNDECIDED,
    full_replay_cost,
    policy_cheapest,
    policy_oracle,
    policy_oracle_density,
    policy_random,
    policy_widest,
    run,
    truth_decision,
)
from certrank.cover import items_of  # noqa: E402
from certrank.predict import make_reversal_policy, reversal_value_table  # noqa: E402
from certrank.sat2023 import Sat2023  # noqa: E402

POLICIES = {
    "random": policy_random,
    "widest": policy_widest,
    "cheapest": policy_cheapest,
    "learn": None,  # 训练后填充
    "oracle_cnt": policy_oracle,
    "oracle_bill": policy_oracle_density,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--A", default="SBVA-sbva_cadical")
    ap.add_argument("--B", default="Kissat_MAB_prop")
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--train", type=int, default=30)
    ap.add_argument("--test", type=int, default=20)
    ap.add_argument("--inst_seed", type=int, default=0)
    ap.add_argument("--seed0", type=int, default=0)
    ap.add_argument("--tiers", type=float, nargs="+", default=[10, 60, 600, 3600])
    ap.add_argument("--a", type=float, default=1.0)
    ap.add_argument("--out", default="results/learn_board.csv")
    args = ap.parse_args()

    d = Sat2023()
    idx = np.random.default_rng(args.inst_seed).choice(d.n_inst, args.n, replace=False)
    hard = d.instance_hardness(exclude=(args.A, args.B))[idx]  # 对齐到档案实例位置
    tiers = np.asarray(args.tiers, dtype=float)

    def scenario(k):
        rng = np.random.default_rng(args.seed0 + k)
        capsA = rng.choice(tiers, size=args.n)
        capsB = rng.choice(tiers, size=args.n)
        arc, tA, tB = d.make_archive(args.A, args.B, capsA, capsB, args.a, idx=idx)
        return arc, tA, tB

    # 训练：同实例、不同档位（监督标签用训练真值，合法）
    train = [scenario(k) for k in range(args.train)]
    table = reversal_value_table(train, [hard] * args.train)
    POLICIES["learn"] = make_reversal_policy(table, hard)
    print(f"价值表条目数：{len(table)}（训练 {args.train} 场景）")

    rows = []
    for k in range(args.train, args.train + args.test):
        arc, tA, tB = scenario(k)
        truth = truth_decision(tA, tB, arc.a, arc.H)
        m = len(items_of(arc))
        full = full_replay_cost(arc)
        row = {"seed": args.seed0 + k, "n": arc.n, "censored": m, "full_cost": full,
               "truth": truth.kind}
        for name, pol in POLICIES.items():
            res = run(pol, arc, tA, tB, seed=args.seed0 + k)
            row[f"{name}_cost"] = res.cost
            row[f"{name}_bill"] = res.total_cost
            row[f"{name}_err"] = int(bool(res.truth) and res.truth.kind != UNDECIDED
                                     and res.decision.kind != res.truth.kind)
        rows.append(row)

    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # 只汇总反转真值场景（学习策略的目标设定）
    sub = [r for r in rows if r["truth"] == REVERSAL]
    n_other = len(rows) - len(sub)
    mbar = float(np.mean([r["censored"] for r in sub])) if sub else float("nan")
    fbar = float(np.mean([r["full_cost"] for r in sub])) if sub else float("nan")
    print(f"\n[sign_reversal] 测试场景 {len(sub)}（另有 {n_other} 个非反转），"
          f"截断记录 {mbar:.1f}，全重跑预算 {fbar:.0f}s")
    print(f"{'策略':<12}{'平均条数':>9}{'平均计费(s)':>13}{'计费节省':>9}{'错误':>5}")
    for name in POLICIES:
        costs = [r[f"{name}_cost"] for r in sub]
        bills = [r[f"{name}_bill"] for r in sub]
        err = sum(r[f"{name}_err"] for r in sub)
        save = 1 - float(np.mean(bills)) / fbar if fbar > 0 else float("nan")
        print(f"{name:<12}{np.mean(costs):>9.2f}{np.mean(bills):>13.1f}{save:>9.1%}{err:>5d}")

    print(f"\n写盘 {out}（n={args.n}, 训练 {args.train} 场景 / 测试 {args.test} 场景）")


if __name__ == "__main__":
    main()
