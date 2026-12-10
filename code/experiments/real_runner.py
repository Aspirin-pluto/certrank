"""实验层（真实数据）：SAT Competition 2023 主轨 × 异质截断 × 策略批量运行。

用法（在 code 目录下）：
    python experiments/real_runner.py --A SBVA-sbva_cadical --B Kissat_MAB_prop \
        --n 80 --scenarios 20 --tiers 10 60 600 3600 --out results/real_board.csv

真值出现「跨预算反转」时对照 k*_reversal，全段胜出时对照 k*（链前缀精确解）。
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
    WIN_A,
    WIN_B,
    full_replay_cost,
    k_star_chain,
    k_star_reversal_lb,
    k_star_reversal_ub_union,
    policy_cheapest,
    policy_hardness,
    policy_adaptive,
    policy_lowcap,
    policy_random,
    policy_round_robin,
    policy_subsample_replay,
    policy_two_scan,
    policy_widest,
    run,
    truth_decision,
)
from certrank.cover import items_of  # noqa: E402
from certrank.sat2023 import Sat2023  # noqa: E402

POLICIES = {
    "random": lambda: policy_random,
    "cheapest": lambda: policy_cheapest,
    "expensive": lambda: policy_two_scan("desc"),
    "round_robin": lambda: policy_round_robin(),
    "subsample_replay": lambda: policy_subsample_replay(0.5),
    "widest": lambda: policy_widest,
}


def _reference(arc, tA, tB, kind):
    if kind == WIN_A:
        return k_star_chain(arc, tA, tB)
    if kind == REVERSAL:
        return k_star_reversal_ub_union(arc, tA, tB)  # 并集上界（=k*，与下界重合时精确）
    return None


def _reference_lb(arc, tA, tB, kind):
    if kind == WIN_A:
        return k_star_chain(arc, tA, tB)      # 链前缀精确
    if kind == REVERSAL:
        return k_star_reversal_lb(arc, tA, tB)  # 单侧下界
    return None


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
    ap.add_argument("--n", type=int, default=80, help="子采样实例数")
    ap.add_argument("--scenarios", type=int, default=20)
    ap.add_argument("--seed0", type=int, default=0, help="旧限时档位抽样种子（随场景递增）")
    ap.add_argument("--inst_seed", type=int, default=None, help="固定实例子采样的种子（缺省=全量）")
    ap.add_argument("--tiers", type=float, nargs="+", default=[10, 60, 600, 3600])
    ap.add_argument("--a", type=float, default=1.0, help="部署区间下端（秒）")
    ap.add_argument("--out", default="results/real_board.csv")
    args = ap.parse_args()

    d = _load(args.year)
    assert args.A in d.solvers, f"未知求解器 {args.A}（{args.year}）"
    assert args.B in d.solvers, f"未知求解器 {args.B}（{args.year}）"
    full_truth = d.truth_decision(args.A, args.B, args.a)
    print(f"配对 {args.A}  vs  {args.B}")
    print(f"全量真值：{full_truth}")

    idx = None
    if args.inst_seed is not None:
        idx = np.random.default_rng(args.inst_seed).choice(d.n_inst, args.n, replace=False)
        sub_truth = d.truth_decision(args.A, args.B, args.a)
        # 子采样真值
        from certrank.certify import truth_decision as _td
        sub_truth = _td(d.true_time(args.A)[idx], d.true_time(args.B)[idx], args.a, d.limit)
        print(f"固定子采样（inst_seed={args.inst_seed}, n={args.n}）真值：{sub_truth}")

    # 外部难度特征（排除被比求解器，保证无结果泄漏），按子采样对齐
    h_full = d.instance_hardness(exclude=(args.A, args.B))
    h = h_full[idx] if idx is not None else h_full
    policies = dict(POLICIES)
    policies["hard_easy"] = lambda: policy_hardness(h, "easy")
    policies["hard_hard"] = lambda: policy_hardness(h, "hard")
    policies["adaptive"] = lambda: policy_adaptive(h)

    rows = []
    for k in range(args.scenarios):
        seed = args.seed0 + k
        rng = np.random.default_rng(seed)
        capsA = rng.choice(np.asarray(args.tiers, dtype=float), size=args.n)
        capsB = rng.choice(np.asarray(args.tiers, dtype=float), size=args.n)
        arc, tA, tB = d.make_archive(args.A, args.B, capsA, capsB, args.a, idx=idx)
        truth = truth_decision(tA, tB, a=arc.a, H=arc.H)
        m = len(items_of(arc))
        full = full_replay_cost(arc)
        ref = _reference(arc, tA, tB, truth.kind)
        ref_lb = _reference_lb(arc, tA, tB, truth.kind)
        row = {"seed": seed, "n": arc.n, "censored": m, "full_cost": full,
               "truth": truth.kind, "ref": ref if ref is not None else "",
               "ref_lb": ref_lb if ref_lb is not None else ""}
        for name, factory in policies.items():
            res = run(factory(), arc, tA, tB, seed=seed)
            row[f"{name}_cost"] = res.cost
            row[f"{name}_bill"] = res.total_cost
            row[f"{name}_err"] = int(res.decision.kind != UNDECIDED
                                     and res.truth is not None and res.truth.kind != UNDECIDED
                                     and res.decision.kind != res.truth.kind)
            row[f"{name}_abstain"] = int(res.decision.kind == UNDECIDED)
            row[f"{name}_real"] = res.realised
        rows.append(row)

    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    for kind in (WIN_A, WIN_B, REVERSAL, UNDECIDED):
        sub = [r for r in rows if r["truth"] == kind]
        if not sub:
            continue
        refs = [r["ref"] for r in sub if r["ref"] != ""]
        refbar = float(np.mean(refs)) if refs else float("nan")
        lbs = [r["ref_lb"] for r in sub if r["ref_lb"] != ""]
        lbbar = float(np.mean(lbs)) if lbs else float("nan")
        mbar = float(np.mean([r["censored"] for r in sub]))
        fbar = float(np.mean([r["full_cost"] for r in sub]))
        rng_str = f"ref 下界 {lbbar:.2f} 上界 {refbar:.2f}" if kind == REVERSAL else f"ref {refbar:.2f}"
        print(f"\n[{kind}] 场景 {len(sub)}，{rng_str} 条，截断记录 {mbar:.1f}，"
              f"全重跑预算 {fbar:.0f}s")
        print(f"{'策略':<11}{'平均条数':>9}{'平均计费(s)':>12}{'条数/下界':>9}{'计费节省':>9}{'错误':>5}{'弃权':>5}")
        for name in policies:
            costs = [r[f"{name}_cost"] for r in sub]
            bills = [r[f"{name}_bill"] for r in sub]
            reals = [r[f"{name}_real"] for r in sub]
            err = sum(r[f"{name}_err"] for r in sub)
            abst = sum(r[f"{name}_abstain"] for r in sub)
            ratio = float(np.mean(costs)) / lbbar if lbbar and lbbar > 0 else float("nan")
            save = 1 - float(np.mean(bills)) / fbar if fbar > 0 else float("nan")
            rsave = 1 - float(np.mean(reals)) / fbar if fbar > 0 else float("nan")
            print(f"{name:<11}{np.mean(costs):>9.2f}{np.mean(bills):>12.1f}{ratio:>9.2f}"
                  f"{save:>9.1%}{err:>5d}{abst:>5d}   realised {np.mean(reals):>9.1f}s {rsave:>7.1%}")

    print(f"\n写盘 {out}（n={args.n}, 场景 {len(rows)}）")


if __name__ == "__main__":
    main()
