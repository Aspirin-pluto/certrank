#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"
"$PYTHON" -B -c 'import sys; sys.exit("Enable Python assertions.") if not __debug__ else None'
"$PYTHON" -B figure_checks/verify.py --supplement .
"$PYTHON" -B figure_checks/check_satsuma.py data/raw/sc2026/scores.csv
"$PYTHON" -B figure_checks/check_pairs.py
"$PYTHON" -B figure_checks/check_disclosures.py .
"$PYTHON" -B figure_checks/verify_table.py .
cmp framework_src/framework.svg plots/framework.svg
"$PYTHON" -B figure_checks/audit_svg.py plots/framework.svg framework_src/data.json
"$PYTHON" -B figure_checks/recheck.py .
"$PYTHON" -B par2/check_witnesses.py --root .
"$PYTHON" -B excess.py
echo "PASS figure checks"
