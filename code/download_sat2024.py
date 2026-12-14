"""下载 SAT Competition 2024 逐实例结果与元数据。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import os
import urllib.request
import zipfile

BASE = "https://satcompetition.github.io/2024/downloads"
OUT = _CR_ROOT + "/data/raw/sc2024"
os.makedirs(OUT, exist_ok=True)

files = {
    "detailed_results.zip": f"{BASE}/detailed_results.zip",
    "meta.csv": f"{BASE}/meta.csv",
}
for name, url in files.items():
    dst = os.path.join(OUT, name)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        print(f"已存在 {name}")
        continue
    print(f"下载 {url}")
    urllib.request.urlretrieve(url, dst)
    print(f"  -> {dst} ({os.path.getsize(dst)} bytes)")

z = os.path.join(OUT, "detailed_results.zip")
if os.path.exists(z):
    with zipfile.ZipFile(z) as zf:
        names = zf.namelist()
        print(f"\nzip 内 {len(names)} 个文件，前 20 个：")
        for n in names[:20]:
            print(" ", n)
