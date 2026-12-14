"""确认 main 轨真实时限：统计 10000.0 哨兵以外、>5000 的真实用时。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import os

BASE = _CR_ROOT + "/data/raw/sc2023"
path = os.path.join(BASE, "results_main_detailed.csv")
with open(path, newline="", encoding="utf-8-sig") as fh:
    rd = csv.reader(fh)
    header = next(rd)
    rows = list(rd)

solvers = header[1:-1]
big = []  # (solver, value) for value in (5000, 10000)
for j, s in enumerate(solvers, start=1):
    for r in rows:
        v = float(r[j])
        if 5000 < v < 10000:
            big.append((s, v))
print(f"严格落在 (5000, 10000) 的值共 {len(big)} 个：")
for s, v in big[:20]:
    print(f"  {s}  {v}")
# 也看 10000 占全体比例，以及 >=5000 的判定
cnt10000 = sum(1 for r in rows for j in range(1, len(solvers) + 1) if float(r[j]) >= 10000)
cnt_ge5000 = sum(1 for r in rows for j in range(1, len(solvers) + 1) if float(r[j]) >= 5000)
print(f"总记录={len(rows) * len(solvers)}，>=10000 的 {cnt10000} 条，>=5000 的 {cnt_ge5000} 条")
