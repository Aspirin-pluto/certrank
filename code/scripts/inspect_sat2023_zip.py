"""列出并解压 SAT 2023 详细结果 zip，打印内部文件清单与首屏。"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import os
import sys
import zipfile

ZIP = _CR_ROOT + "/data/raw/sc2023-detailed-results.zip"
OUT = _CR_ROOT + "/data/raw/sc2023"


def main():
    with zipfile.ZipFile(ZIP) as z:
        names = z.namelist()
        print(f"共 {len(names)} 个条目，前 40 个：")
        for n in names[:40]:
            info = z.getinfo(n)
            print(f"  {info.file_size:>9}  {n}")
        if len(names) > 40:
            print(f"  ... 其余 {len(names) - 40} 个")
        os.makedirs(OUT, exist_ok=True)
        z.extractall(OUT)
        print(f"已解压到 {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
