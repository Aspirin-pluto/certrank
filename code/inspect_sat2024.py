"""解压并检查 SAT 2024 detailed_main.csv 与 meta.csv 的格式。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import os
import zipfile
import csv

OUT = _CR_ROOT + "/data/raw/sc2024"
z = os.path.join(OUT, "detailed_results.zip")
with zipfile.ZipFile(z) as zf:
    zf.extractall(OUT)

main = os.path.join(OUT, "detailed_main.csv")
meta = os.path.join(OUT, "meta.csv")

print("=== detailed_main.csv ===")
with open(main, newline="", encoding="utf-8-sig") as fh:
    rd = csv.reader(fh)
    header = next(rd)
    print(f"列数 {len(header)}")
    print("前 12 列：", header[:12])
    print("后 4 列：", header[-4:])
    rows = list(rd)
    print(f"数据行数 {len(rows)}")
    print("前 2 行前 6 列：", [r[:6] for r in rows[:2]])
    print("前 2 行后 4 列：", [r[-4:] for r in rows[:2]])

print("\n=== meta.csv ===")
with open(meta, newline="", encoding="utf-8-sig") as fh:
    rd = csv.DictReader(fh)
    cols = rd.fieldnames
    print(f"列：{cols}")
    first = next(rd)
    print("首行：", {k: first[k] for k in cols})
    # 找超时哨兵
    for row in rd:
        pass
