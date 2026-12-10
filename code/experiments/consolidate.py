"""汇总三个真实数据集的看板 CSV，产出可支撑论文写作的跨数据集结论表（markdown）。"""

import csv
import os
import sys

import numpy as np

RESULTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")

BOARDS = [
    ("SAT 2022", "Kissat_MAB-HyWalk", "kissat_pre", "real_board_2022_v5.csv"),
    ("SAT 2023", "SBVA-sbva_cadical", "Kissat_MAB_prop", "real_board_2023_v4.csv"),
    ("SAT 2024", "hKis-bva", "Kissat_MAB_ESA", "real_board_2024_v4.csv"),
]

POLICIES = ["cheapest", "round_robin", "random", "expensive",
            "subsample_replay", "hard_easy", "hard_hard", "widest"]


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    out = []
    out.append("# 跨数据集实验结论汇总\n")
    out.append("n=80, inst_seed=0, 各 20 场景；异质截断档位 10/60/600/3600s；判定 0 错误。\n")
    out.append("「计费节省」= 1 - 平均计费 / 全重跑预算；「条数/下界」= 平均补查条数 / 反转下界 LB。\n")

    # 表 1：判定类型分布
    out.append("\n## 判定类型分布\n")
    out.append("| 数据集 | 配对 | 反转 | A 全胜 | B 全胜 | 未决 |")
    out.append("|---|---|---|---|---|---|")
    for label, A, B, fn in BOARDS:
        rows = load(os.path.join(RESULTS, fn))
        from collections import Counter
        c = Counter(r["truth"] for r in rows)
        out.append(f"| {label} | {A} vs {B} | {c.get('sign_reversal', 0)} "
                   f"| {c.get('A_wins_all_budgets', 0)} | {c.get('B_wins_all_budgets', 0)} "
                   f"| {c.get('undecided', 0)} |")

    # 表 2：反转场景的下界/上界/全重跑
    out.append("\n## 反转场景：下界 LB / 并集上界 UB / 全重跑预算（均值）\n")
    out.append("| 数据集 | 下界 LB | 并集上界 UB | 全重跑预算(s) |")
    out.append("|---|---|---|---|")
    for label, A, B, fn in BOARDS:
        rows = load(os.path.join(RESULTS, fn))
        rev = [r for r in rows if r["truth"] == "sign_reversal"]
        if not rev:
            continue
        lb = np.mean([float(r["ref_lb"]) for r in rev if r["ref_lb"] != ""])
        ub = np.mean([float(r["ref"]) for r in rev if r["ref"] != ""])
        full = np.mean([float(r["full_cost"]) for r in rev])
        out.append(f"| {label} | {lb:.2f} | {ub:.2f} | {full:.0f} |")

    out.append("\n> 列含义：LB = 单侧最优集合规模的最大值；UB = 两侧最优集合的并集（可行上界）。"
               "LB ≤ k* ≤ UB。主实验 60/60 场景与扩展扫描 640/640 行经 ILP 确认 UB = 精确 k*；"
               "2024 n=40 的 20 行 LB 偏松 3–10 条，故下表「条数/LB」只能读作相对单侧下界的比值，"
               "不是相对精确最优的比值。\n")

    # 表 3：各策略（反转场景均值）
    out.append("\n## 各策略（反转场景均值，判定 0 错误）\n")
    header = "| 策略 | " + " | ".join(f"{label} 条数 | {label} 计费节省 | {label} 条数/下界"
                                       for label, *_ in BOARDS) + " |"
    out.append(header)
    out.append("|---|" + "---|" * (3 * len(BOARDS)))
    for name in POLICIES:
        cells = []
        for label, A, B, fn in BOARDS:
            rows = load(os.path.join(RESULTS, fn))
            rev = [r for r in rows if r["truth"] == "sign_reversal"]
            costs = [float(r[f"{name}_cost"]) for r in rev]
            bills = [float(r[f"{name}_bill"]) for r in rev]
            lbs = [float(r["ref_lb"]) for r in rev if r["ref_lb"] != ""]
            ffull = [float(r["full_cost"]) for r in rev]
            err = sum(int(r[f"{name}_err"]) for r in rev)
            abst = sum(int(r[f"{name}_abstain"]) for r in rev)
            mc = float(np.mean(costs))
            mb = float(np.mean(bills))
            ratio = mc / np.mean(lbs) if lbs and np.mean(lbs) > 0 else float("nan")
            save = 1 - mb / np.mean(ffull) if np.mean(ffull) > 0 else float("nan")
            suffix = ""
            if abst:
                suffix = f" (弃权{abst})"
            if err:
                suffix += f" ⚠错误{err}"
            cells.append(f"{mc:.2f} | {save:.1%}{suffix} | {ratio:.2f}")
        out.append(f"| {name} | " + " | ".join(cells) + " |")

    text = "\n".join(out)
    dest = os.path.join(RESULTS, "cross_dataset_summary.md")
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    print(f"\n写盘 {dest}")


if __name__ == "__main__":
    main()
