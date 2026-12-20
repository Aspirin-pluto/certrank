"""Run the original study and, for verify/full, the current paper checks."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "archive" / "fixed_archive"


def main():
    args = sys.argv[1:]
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    subprocess.run([sys.executable, "-B", "run.py", *args], cwd=ARCHIVE, check=True)
    if any(x in ("verify", "full") for x in args) and not {"--help", "-h"}.intersection(args):
        for script in ("sat2027/check.py", "rank_reversal/demo.py"):
            subprocess.run([sys.executable, "-B", script], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
