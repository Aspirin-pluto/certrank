"""分析 SAT 2023 详细结果：实例数、求解器数、超时哨兵、nolimit 完整性。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import os

BASE = _CR_ROOT + "/data/raw/sc2023"


def stats(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rd = csv.reader(fh)
        header = next(rd)
        rows = list(rd)
    n_inst = len(rows)
    solvers = header[1:-1]  # 去掉 hash 与 vresult
    n_solv = len(solvers)
    # 每个求解器列的最大/最小值、超时哨兵出现次数
    print(f"\n=== {os.path.basename(path)} ===")
    print(f"实例数={n_inst}  求解器数={n_solv}  末列={header[-1]}")
    sentinel_counts = {}
    for j, s in enumerate(solvers, start=1):
        vals = []
        for r in rows:
            try:
                vals.append(float(r[j]))
            except (ValueError, IndexError):
                pass
        mx = max(vals) if vals else None
        mn = min(vals) if vals else None
        # 哨兵 = 出现最多的值（取众数，若重复率高）
        from collections import Counter
        cnt = Counter(vals)
        top, top_n = cnt.most_common(1)[0]
        sentinel_counts.setdefault(top, []).append(s)
        print(f"  {s[:38]:40s} n={len(vals):4d} min={mn:.2f} max={mx:.2f} 众数={top:.1f}x{top_n}")
    print("--- 按众数哨兵分组 ---")
    for sent, names in sorted(sentinel_counts.items()):
        print(f"  哨兵 {sent:.1f}: {len(names)} 个求解器")
    return n_inst, solvers, rows


stats(os.path.join(BASE, "results_main_detailed.csv"))
stats(os.path.join(BASE, "results_nolimit_detailed.csv"))
