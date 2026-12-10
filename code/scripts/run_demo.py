"""最小闭环演示：判定 → 最少补查 → 策略 → 指标。

用法（在 code 目录下）：
    python scripts/run_demo.py
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from certrank import (  # noqa: E402
    case5_archive,
    crossing_archive,
    four_instance_checks,
    k_star_chain,
    k_star_at,
    random_archive,
    run,
    policy_random,
    policy_widest,
    policy_lowcap,
    policy_two_scan,
    policy_oracle,
    summarize,
)


def line(title):
    print("\n" + title)
    print("-" * len(title))


def main():
    line("1. 四实例反例：只看两端会漏掉中段反转")
    chk = four_instance_checks()
    print(f"  预算 5 : 总差 {chk[5.0]:+.2f}")
    print(f"  预算 14: 总差 {chk[14.0]:+.2f}   <- 中段已反转")
    print(f"  预算 20: 总差 {chk[20.0]:+.2f}")

    line("2. 五实例构造：单点最少 vs 联合最少")
    arc = case5_archive()
    tA = np.array([6.0, 14.0, 4.0, 9.0])
    tB = np.array([9.0, 19.0, 17.0, 18.0])
    print(f"  预算 5  单点最少补查: {k_star_at(arc, tA, tB, 5.0)}")
    print(f"  预算 20 单点最少补查: {k_star_at(arc, tA, tB, 20.0)}")
    print(f"  全段联合最少补查 k*: {k_star_chain(arc, tA, tB)}")

    line("3. 交叉档案应判为反转")
    from certrank import certify

    print("  " + str(certify(crossing_archive())))

    line("4. 随机档案上的策略对比（n=12，20 组场景）")
    rows = []
    for seed in range(20):
        arc, tA, tB = random_archive(n=12, seed=seed, shift=0.25)
        row = {"seed": seed}
        for name, pol in (
            ("random", policy_random),
            ("widest", policy_widest),
            ("lowcap", policy_lowcap),
            ("scan↑", policy_two_scan("asc")),
            ("scan↓", policy_two_scan("desc")),
            ("oracle", policy_oracle),
        ):
            res = run(pol, arc, tA, tB, seed=seed)
            row[name] = (res.cost, res.decision.kind, res.correct)
        row["k*"] = k_star_chain(arc, tA, tB)
        rows.append(row)

    names = ["random", "widest", "lowcap", "scan↑", "scan↓", "oracle"]
    print(f"  {'策略':<8}{'平均补查':>9}{'覆盖率':>8}{'错误':>6}{'弃权':>6}{'k*均值':>9}")
    for name in names:
        costs = [r[name][0] for r in rows]
        dec = [r[name][1] for r in rows]
        corr = [r[name][2] for r in rows]
        cov = sum(1 for d in dec if d != "undecided") / len(dec)
        err = sum(1 for c in corr if c is False)
        ab = sum(1 for d in dec if d == "undecided")
        print(f"  {name:<8}{np.mean(costs):>9.2f}{cov:>8.1%}{err:>6d}{ab:>6d}"
              f"{np.mean([r['k*'] for r in rows if r['k*'] is not None]):>9.2f}")

    line("5. 指标汇总（widest 策略）")
    results = []
    for seed in range(20):
        arc, tA, tB = random_archive(n=12, seed=seed, shift=0.25)
        results.append(run(policy_widest, arc, tA, tB, seed=seed))
    s = summarize(results)
    for k, v in s.items():
        print(f"  {k:<14}{v if isinstance(v, (int, str)) else round(float(v), 4)}")


if __name__ == "__main__":
    main()
