"""实验层：结构化场景 × 策略的批量运行，产出可复核的看板。

用法（在 code 目录下）：
    python experiments/runner.py --p 0.6 --n 12 --scenarios 60 --out results/board.csv

p > 0.5 → 真值多为「A 全段胜」，对照 k*（最少补查条数）；
p < 0.5 → 真值多为「跨预算反转」，对照 k*_reversal。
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
    k_star_reversal,
    policy_cheapest,
    policy_lowcap,
    policy_oracle,
    policy_oracle_density,
    policy_random,
    policy_two_scan,
    policy_widest,
    run,
    structured_archive,
    truth_decision,
)
from certrank.cover import items_of  # noqa: E402
from certrank import predict  # noqa: E402

POLICIES = {
    "random": policy_random,
    "widest": policy_widest,
    "lowcap": policy_lowcap,
    "cheapest": policy_cheapest,
    "scan_asc": policy_two_scan("asc"),
    "scan_desc": policy_two_scan("desc"),
    "oracle_cnt": policy_oracle,
    "oracle_bill": policy_oracle_density,
}


def _reference(arc, tA, tB, kind):
    if kind == WIN_A:
        return k_star_chain(arc, tA, tB)
    if kind == REVERSAL:
        return k_star_reversal(arc, tA, tB)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--p", type=float, default=0.6)
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--scenarios", type=int, default=60)
    ap.add_argument("--seed0", type=int, default=0)
    ap.add_argument("--train", type=int, default=20)
    ap.add_argument("--out", default="results/board.csv")
    args = ap.parse_args()

    policies = dict(POLICIES)

    train = []
    for j in range(args.train):
        arc_t, ta, tb = structured_archive(n=args.n, p=args.p, seed=10000 + j)
        train.append((arc_t, ta, tb))
    policies["predict"] = predict.make_policy(predict.value_table(train))

    rows = []
    for k in range(args.scenarios):
        seed = args.seed0 + k
        arc, tA, tB = structured_archive(n=args.n, p=args.p, seed=seed)
        truth = truth_decision(tA, tB, a=arc.a, H=arc.H)
        m = len(items_of(arc))
        full = full_replay_cost(arc)
        ref = _reference(arc, tA, tB, truth.kind)
        row = {"seed": seed, "n": arc.n, "censored": m, "full_cost": full,
               "truth": truth.kind, "ref": ref}
        for name, pol in policies.items():
            res = run(pol, arc, tA, tB, seed=seed)
            row[f"{name}_cost"] = res.cost
            row[f"{name}_bill"] = res.total_cost
            row[f"{name}_dec"] = res.decision.kind
            row[f"{name}_err"] = int(bool(res.truth) and res.truth.kind != UNDECIDED
                                     and res.decision.kind != res.truth.kind)
        rows.append(row)

    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    kinds = {}
    for kind in (WIN_A, WIN_B, REVERSAL, UNDECIDED):
        sub = [r for r in rows if r["truth"] == kind]
        if not sub:
            continue
        refs = [r["ref"] for r in sub if r["ref"] is not None]
        refbar = np.mean(refs) if refs else float("nan")
        mbar = np.mean([r["censored"] for r in sub])
        fbar = np.mean([r["full_cost"] for r in sub])
        kinds[kind] = (len(sub), refbar, mbar, fbar)
        print(f"\n[{kind}] 场景 {len(sub)}，ref {refbar:.2f} 条，截断记录 {mbar:.1f}，"
              f"全重跑代价 {fbar:.0f}")
        print(f"{'策略':<11}{'平均条数':>9}{'平均计费':>10}{'覆盖':>7}{'错误':>5}{'弃权':>5}"
              f"{'条数/ref':>9}{'计费节省':>9}")
        for name in policies:
            costs = [r[f"{name}_cost"] for r in sub]
            bills = [r[f"{name}_bill"] for r in sub]
            cov = np.mean([r[f"{name}_dec"] != UNDECIDED for r in sub])
            err = sum(r[f"{name}_err"] for r in sub)
            ab = sum(r[f"{name}_dec"] == UNDECIDED for r in sub)
            ratio = np.mean(costs) / refbar if refbar and refbar > 0 else float("nan")
            save = 1 - np.mean(bills) / fbar if fbar > 0 else float("nan")
            print(f"{name:<11}{np.mean(costs):>9.2f}{np.mean(bills):>10.1f}{cov:>7.1%}"
                  f"{err:>5d}{ab:>5d}{ratio:>9.2f}{save:>9.1%}")

    print(f"\n写盘 {out}（p={args.p}, n={args.n}, 场景 {len(rows)}）")


if __name__ == "__main__":
    main()
