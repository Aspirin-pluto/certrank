# -*- coding: utf-8 -*-
"""Download and unpack a wheel from PyPI into the workspace site dir.

pip is unusable here (its own temp handling is denied by the sandbox), but a
wheel is just a zip: fetch it, extract it, put its bundled DLLs next to the
extension modules.
"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import glob
import json
import os
import shutil
import sys
import urllib.request
import zipfile

SITE = _CR_ROOT + "/_site"
WHL = os.path.join(SITE, "whl")
os.makedirs(WHL, exist_ok=True)


def pick(pkg, prefer=("cp312", "win_amd64")):
    meta = json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{pkg}/json", timeout=60))
    files = meta["urls"]
    cand = [f for f in files if all(p in f["filename"] for p in prefer)]
    if not cand:
        cand = [f for f in files if prefer[-1] in f["filename"]]
    if not cand:
        cand = files
    # stable sort: wheels first, then largest (usually the one with the solver bundled)
    cand.sort(key=lambda f: ("win_amd64" not in f["filename"], -f["size"]))
    return cand[0]


def main(pkg):
    f = pick(pkg)
    dst = os.path.join(WHL, f["filename"])
    if not os.path.exists(dst):
        print("downloading", f["filename"], round(f["size"] / 1e6, 1), "MB")
        urllib.request.urlretrieve(f["url"], dst)
    else:
        print("cached", f["filename"])
    with zipfile.ZipFile(dst) as z:
        z.extractall(SITE)
    # move any bundled DLLs out of the .data/platlib sandbox so the .pyd can see them
    for dll in glob.glob(os.path.join(SITE, "*.data", "platlib", "*")):
        target = os.path.join(SITE, os.path.basename(dll))
        if not os.path.exists(target):
            shutil.copy2(dll, target)
            print("placed", os.path.basename(dll))
    print("unpacked", f["filename"])


if __name__ == "__main__":
    main(sys.argv[1])
