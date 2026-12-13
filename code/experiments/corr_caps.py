"""压力测试：当旧限时与实例难度相关时，便宜优先还灵不灵。

论文 §7.2/§7.3 自己点名的唯一反证条件：
「a record censored precisely because it was slow would be both the most
expensive to re-verify and the most informative, and the price ordering would
lose its purchase. Nothing in our data tests that regime.」

本脚本把这个 regime 造出来：
  inc  ：越难 -> 旧限时越大（难例昂贵且信息量大，便宜优先应吃亏）
  dec  ：越难 -> 旧限时越小（难例便宜，便宜优先应占便宜）
  rand ：现行做法（每记录独立均匀抽档位）作为对照

难度 d_i = 该实例上失败（t >= limit）的求解器比例。
四个难度四分位各取一档 cap，同一实例的两个求解器共用同一档（一次 study 一个 cap）。

用法：
  python experiments/corr_caps.py --n 80 --scenarios 10 --out results/corr_caps.csv
"""
import argparse
import csv
import os
import sys

import numpy as np

_CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _CODE)

from certrank.sat2023 import Sat2023  # noqa: E402
from certrank.certify import truth_decision, REVERSAL, WIN_A  # noqa: E402
from certrank.cover import (  # noqa: E402
    full_replay_cost,
    k_star_chain,
    k_star_reversal_lb,
    k_star_reversal_ub_union,
    record_cost,
)
from certrank.policies import (  # noqa: E402
    policy_cheapest,
    policy_hardness,
    policy_random,
    policy_round_robin,
    run,
)

TIERS = np.array([10.0, 60.0, 600.0, 3600.0])  # 与主实验 real_runner 默认档位一致
REGIMES = {
    "dec": TIERS[::-1],           # 易 -> 小 cap；难 -> 大 cap（对便宜优先最不利）
    "inc": TIERS,                 # 易 -> 大 cap；难 -> 小 cap
    "rand": None,                 # 均匀独立抽档（现行做法）
}


def failure_rate(T, limit):
    return (T >= limit).mean(axis=1)


def caps_by_regime(d, regime, rng):
    """按难度四分位给每个实例一个 cap；返回 len(d) 的数组。"""
    if regime == "rand":
        return TIERS[rng.integers(0, len(TIERS), size=len(d))]
    order = np.argsort(d)                       # 从易到难
    groups = np.array_split(order, len(TIERS))
    table = REGIMES[regime]                     # 由易到难的档位
    caps = np.empty(len(d), dtype=float)
    for g, group in enumerate(groups):
        caps[group] = table[g]
    return caps


def reference(arc, tA, tB, kind):
    if kind == WIN_A:
        return k_star_chain(arc, tA, tB), k_star_chain(arc, tA, tB)
    if kind == REVERSAL:
        return k_star_reversal_lb(arc, tA, tB), k_star_reversal_ub_union(arc, tA, tB)
    return float("nan"), float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--scenarios", type=int, default=10)
    ap.add_argument("--inst_seed", type=int, default=0)
    ap.add_argument("--a", type=float, default=1.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--year", default="2023", choices=["2022", "2023", "2024"])
    args = ap.parse_args()
    if args.out is None:
        args.out = os.path.join(_CODE, "results", f"corr_caps_{args.year}.csv")

    _DATA = os.path.join(_CODE, "..", "data", "raw")
    if args.year == "2022":
        ds = Sat2023(main_csv=os.path.join(_DATA,"sc2022","results_main_detailed.csv"),
                     meta_csv=os.path.join(_DATA,"sc2022","bench_meta.csv"), limit=5000.0)
        A, B = "Kissat_MAB-HyWalk", "kissat_pre"
    elif args.year == "2024":
        ds = Sat2023(main_csv=os.path.join(_DATA,"sc2024","detailed_main.csv"),
                     meta_csv=os.path.join(_DATA,"sc2024","meta.csv"), limit=5000.0)
        A, B = "hKis-bva", "Kissat_MAB_ESA"
    else:
        ds = Sat2023()
        A, B = "SBVA-sbva_cadical", "Kissat_MAB_prop"
    names = list(ds.solvers)
    if A not in names or B not in names:
        A, B = names[0], names[1]
    diff = failure_rate(ds.T, ds.limit)

    rows = []
    for regime in ("rand", "inc", "dec"):
        for s in range(args.scenarios):
            rng = np.random.default_rng(10_000 + s)
            idx = np.random.default_rng(args.inst_seed).choice(len(diff), size=args.n, replace=False)
            idx.sort()
            caps = caps_by_regime(diff[idx], regime, rng)
            arc, tA, tB = ds.make_archive(A, B, caps, caps, args.a, idx=idx)
            kind = truth_decision(tA, tB, arc.a, arc.H).kind
            k_lo, k_hi = reference(arc, tA, tB, kind)
            full = full_replay_cost(arc)
            hard = diff[idx]
            strats = {
                "cheapest": policy_cheapest,
                "round_robin": policy_round_robin(),
                "hard_easy": policy_hardness(hard, "easy"),
                "hard_hard": policy_hardness(hard, "hard"),
                "random": policy_random,
            }
            for name, strat in strats.items():
                r = run(strat, arc, tA, tB, seed=s)
                bill = float(r.total_cost)
                rows.append({
                    "dataset": args.year, "regime": regime, "scenario": s, "kind": kind,
                    "strategy": name, "records": int(r.cost),
                    "abstain": int(r.decision.kind == "undecided"),
                    "bill": bill,
                    "saving": 1.0 - bill / full if full else float("nan"),
                    "k_lb": k_lo, "k_ub": k_hi,
                })
            print(f"{regime} s={s:02d} {kind:18s} k*=[{k_lo:.1f},{k_hi:.1f}]", flush=True)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("saved", args.out)

    import collections
    agg = collections.defaultdict(list)
    for r in rows:
        agg[(r["regime"], r["strategy"])].append(r)
    print("\nregime  strategy      records  saving   (mean over scenarios)")
    for (reg, st), rs in sorted(agg.items()):
        rec = np.mean([r["records"] for r in rs])
        sav = np.nanmean([r["saving"] for r in rs])
        print(f"{reg:6s}  {st:12s}  {rec:7.2f}  {sav*100:6.1f}%")


if __name__ == "__main__":
    main()
