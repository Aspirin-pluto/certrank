#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
task="${1:-all}"
alias_name="${2:-pc2}"
py="${PYTHON:-python3.12}"
if ! command -v "$py" >/dev/null 2>&1; then py=python3; fi
"$py" -c 'import sys; assert sys.version_info[:2]==(3,12), "Please use Python 3.12"'
if [ "$task" = "all" ] || [ "$task" = "hold" ] || [ "$task" = "competition" ]; then
    command -v "${CC:-cc}" >/dev/null || { echo "A C compiler is required"; exit 1; }
    command -v "${CXX:-c++}" >/dev/null || { echo "A C++ compiler is required"; exit 1; }
fi
if [ ! -x .venv/bin/python ]; then "$py" -m venv .venv; fi
.venv/bin/python -m pip install -r requirements-long.txt
.venv/bin/python replicate.py smoke --host "$alias_name"
if [ "$task" != "smoke" ]; then .venv/bin/python replicate.py "$task" --host "$alias_name"; fi
