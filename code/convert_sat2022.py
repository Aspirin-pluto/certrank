"""把 SAT 2022 main-seq.csv 转成与 2023/2024 相同的规范格式，复用 Sat2023 适配器。

2022 格式：hash, benchmark, verified-result, claimed-result, <50 求解器>（无 vresult、无独立 meta）。
规范格式：results_main_detailed.csv（hash, <求解器>, vresult）+ bench_meta.csv（hash,author,family,filename）。
"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import os
import shutil

SRC = _CR_ROOT + "/data/raw/sc2022/main-seq.csv"
OUT = _CR_ROOT + "/data/raw/sc2022"
CANON = os.path.join(OUT, "results_main_detailed.csv")
META = os.path.join(OUT, "bench_meta.csv")

with open(SRC, newline="", encoding="utf-8-sig") as fh:
    rd = csv.reader(fh)
    header = next(rd)
    rows = list(rd)

# hash, benchmark, verified-result, claimed-result, <solvers>
solvers = header[4:]
print(f"求解器 {len(solvers)} 个，实例 {len(rows)} 个")
print("求解器前 5：", solvers[:5], "… 后 2：", solvers[-2:])

# 哨兵校验：没有值落在 (5000, 10000)
import sys
vals = []
for r in rows:
    for c in r[4:]:
        try:
            vals.append(float(c))
        except ValueError:
            pass
mid = [v for v in vals if 5000.0 < v < 10000.0]
print(f"数值范围 [{min(vals):.1f}, {max(vals):.1f}]，(5000,10000) 内 {len(mid)} 个")

with open(CANON, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["hash"] + solvers + ["vresult"])
    for r in rows:
        h = r[0]
        vres = r[2] if len(r) > 2 else "unknown"
        w.writerow([h] + r[4:] + [vres])

with open(META, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["hash", "author", "family", "filename"])
    for r in rows:
        w.writerow([r[0], "", "", r[1]])

print(f"写盘 {CANON}")
print(f"写盘 {META}")
