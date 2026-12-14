"""下载 SAT Competition 2022 逐实例结果并检查格式。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import os
import urllib.request
import zipfile
import csv

OUT = _CR_ROOT + "/data/raw/sc2022"
os.makedirs(OUT, exist_ok=True)
z = os.path.join(OUT, "sc2022-detailed-results.zip")
url = "https://satcompetition.github.io/2022/downloads/sc2022-detailed-results.zip"
if not os.path.exists(z) or os.path.getsize(z) == 0:
    print(f"下载 {url}")
    urllib.request.urlretrieve(url, z)
    print(f"  -> {os.path.getsize(z)} bytes")
with zipfile.ZipFile(z) as zf:
    names = zf.namelist()
    print(f"zip 内 {len(names)} 个文件：")
    for n in names:
        print(" ", n)
    # 解压
    zf.extractall(OUT)

# 找主轨 main csv 并检查
for f in sorted(os.listdir(OUT)):
    if f.endswith(".csv"):
        p = os.path.join(OUT, f)
        with open(p, newline="", encoding="utf-8-sig") as fh:
            rd = csv.reader(fh)
            header = next(rd)
            rows = list(rd)
        print(f"\n=== {f}：列 {len(header)}，行 {len(rows)} ===")
        print("  前 8 列：", header[:8])
        print("  后 2 列：", header[-2:])
        # 哨兵检测：找最大值
        import re
        vals = []
        for r in rows[:200]:
            for c in r[1:-1]:
                try:
                    vals.append(float(c))
                except ValueError:
                    pass
        if vals:
            print(f"  数值范围 [{min(vals):.1f}, {max(vals):.1f}]")
