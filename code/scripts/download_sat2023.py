"""下载 SAT Competition 2023 逐实例运行时间数据（真实公开数据集）。

用 stdlib urllib（走 python 自带 OpenSSL，不依赖 Windows schannel 凭据），
规避沙箱下 curl.exe / Invoke-WebRequest 的 TLS 凭据失败。
"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import os
import sys
import urllib.request

URL = "https://satcompetition.github.io/2023/downloads/sc2023-detailed-results.zip"
DEST = _CR_ROOT + "/data/raw/sc2023-detailed-results.zip"


def main():
    os.makedirs(os.path.dirname(DEST), exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "certrank/0.1"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(DEST, "wb") as fh:
        total = 0
        while True:
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            fh.write(chunk)
            total += len(chunk)
            if total % (1 << 22) < (1 << 16):
                print(f"downloaded {total / 1e6:.1f} MB", flush=True)
    size = os.path.getsize(DEST)
    print(f"DONE {DEST} size={size} bytes ({size / 1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
