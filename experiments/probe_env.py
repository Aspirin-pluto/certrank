"""Probe the local environment for SAT solvers, indexes and data."""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import importlib
import os
import subprocess
import sys
import time
import urllib.request

print("python", sys.version.split()[0], sys.executable)

for mod in ("pysat", "pycosat", "numpy", "scipy", "matplotlib", "pandas"):
    try:
        m = importlib.import_module(mod)
        print(f"{mod}: OK {getattr(m, '__version__', '')}")
    except Exception as exc:  # noqa: BLE001
        print(f"{mod}: MISSING ({type(exc).__name__})")

t0 = time.time()
try:
    with urllib.request.urlopen("https://pypi.org/simple/", timeout=8) as r:
        print("pypi:", r.status, round(time.time() - t0, 2), "s")
except Exception as exc:  # noqa: BLE001
    print("pypi: FAIL", type(exc).__name__, str(exc)[:120])

root = _CR_ROOT
cnf_dir = os.path.join(root, "data", "r3sat")
files = sorted(os.listdir(cnf_dir)) if os.path.isdir(cnf_dir) else []
print("cnf files:", len(files))
if files:
    with open(os.path.join(cnf_dir, files[0]), "r", encoding="utf-8", errors="replace") as fh:
        head = [next(fh).strip() for _ in range(3)]
    print("cnf head:", head)

# look for competition archives
for sub in ("data", "code", "release_20261213"):
    p = os.path.join(root, sub)
    if os.path.isdir(p):
        print(sub, "->", sorted(os.listdir(p))[:12])
