"""A：受控排序消融。

候选集合恒为全部截断记录，每步只挑一条，只换排序键（旧限时 / 难度 / 随机）。
用来回答：节省到底来自「代价信号」，还是「挑实例」本身。

用法（在 code/ 下）：
    python experiments/ablation_ordering.py --year 2023 --A SBVA-sbva_cadical \
        --B Kissat_MAB_prop --n 80 --scenarios 20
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
    k_star_reversal_ub_union,
    run,
    truth_decision,
)
from certrank.cover import items_of, record_cost  # noqa: E402
from certrank.sat2023 import Sat2023  # noqa: E402

_CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DATA = os.path.join(_CODE, "..", "data", "raw")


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


def make_greedy(key, h):
    """同一条贪心规则，只换排序键；候选集恒为当前全部截断记录。"""

    def _p(arc, its, rng, tA=None, tB=None):
        if key == "cap":
            return min(its, key=lambda it: record_cost(arc, it))
        if key == "difficulty_easy":   # 易例优先：h 大（被其余求解器解决比例高）
            return min(its, key=lambda it: (-float(h[it.i]), record_cost(arc, it)))
        if key == "difficulty_hard":   # 难例优先：h 小
            return min(its, key=lambda it: (float(h[it.i]), record_cost(arc, it)))
        if key == "random":
            return its[int(rng.integers(len(its)))]
        raise ValueError(key)

    return _p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", default="2023", choices=["2022", "2023", "2024"])
    ap.add_argument("--A", default="SBVA-sbva_cadical")
    ap.add_argument("--B", default="Kissat_MAB_prop")
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--scenarios", type=int, default=20)
    ap.add_argument("--seed0", type=int, default=0)
    ap.add_argument("--inst_seed", type=int, default=0)
    ap.add_argument("--tiers", type=float, nargs="+", default=[10, 60, 600, 3600])
    ap.add_argument("--a", type=float, default=1.0)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    if args.out is None:
        args.out = f"results/ablation_ordering_{args.year}.csv"

    d = _load(args.year)
    assert args.A in d.solvers and args.B in d.solvers, "未知求解器"

    idx = np.random.default_rng(args.inst_seed).choice(d.n_inst, args.n, replace=False)
    h_full = d.instance_hardness(exclude=(args.A, args.B))
    h = h_full[idx]

    keys = ["cap", "difficulty_easy", "difficulty_hard", "random"]
    rows = []
    for k in range(args.scenarios):
        seed = args.seed0 + k
        rng = np.random.default_rng(seed)
        capsA = rng.choice(np.asarray(args.tiers, dtype=float), size=args.n)
        capsB = rng.choice(np.asarray(args.tiers, dtype=float), size=args.n)
        arc, tA, tB = d.make_archive(args.A, args.B, capsA, capsB, args.a, idx=idx)
        truth = truth_decision(tA, tB, a=arc.a, H=arc.H)
        if truth.kind == UNDECIDED:
            continue
        m = len(items_of(arc))
        full = full_replay_cost(arc)
        ref = k_star_reversal_ub_union(arc, tA, tB) if truth.kind == REVERSAL else None
        row = {"year": args.year, "seed": seed, "n": arc.n, "censored": m,
               "full_cost": full, "truth": truth.kind,
               "ref": ref if ref is not None else ""}
        for key in keys:
            r = run(make_greedy(key, h), arc, tA, tB, seed=seed)
            row[key + "_cost"] = r.cost
            row[key + "_bill"] = round(r.total_cost, 3)
            row[key + "_ok"] = int(r.correct) if r.correct is not None else -1
        rows.append(row)
        print(f"[{args.year}] seed={seed} truth={truth.kind} m={m} "
              + " ".join(f"{key}={row[key + '_cost']}/{row[key + '_bill']:.0f}"
                         for key in keys))

    if rows:
        print(f"\n== {args.year} 汇总（{len(rows)} 场景）==")
        print(f"{'策略':<16}{'条数':>8}{'账单':>10}{'省账单':>8}{'错误':>6}")
        for key in keys:
            c = np.mean([r[key + "_cost"] for r in rows])
            b = np.mean([r[key + "_bill"] for r in rows])
            f = np.mean([r["full_cost"] for r in rows])
            e = sum(r[key + "_ok"] == 0 for r in rows)
            print(f"{key:<16}{c:>8.2f}{b:>10.1f}{100 * (1 - b / f):>7.1f}%{e:>6}")
        refs = [r["ref"] for r in rows if r["ref"] not in ("", None)]
        if refs:
            print(f"k*(并集) 均值 {np.mean(refs):.2f}")
        os.makedirs(os.path.dirname(os.path.join(_CODE, args.out)) or ".", exist_ok=True)
        out = os.path.join(_CODE, args.out)
        with open(out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f"saved {out}")


if __name__ == "__main__":
    main()
