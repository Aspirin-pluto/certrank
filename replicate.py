"""Forward the original timing commands to the archived study."""
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    folder = Path(__file__).resolve().parent / "archive" / "fixed_archive"
    command = [sys.executable, "-B", "replicate.py", *sys.argv[1:]]
    raise SystemExit(subprocess.call(command, cwd=folder))
