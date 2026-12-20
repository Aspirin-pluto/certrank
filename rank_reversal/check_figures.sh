#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"
"$PYTHON" -B -c 'import sys; sys.exit("Enable Python assertions.") if not __debug__ else None'
"$PYTHON" -B figure_checks/selection.py
cmp framework_src/framework.svg plots/framework.svg
cmp framework_src/framework.pdf plots/framework.pdf
"$PYTHON" -B framework_src/check_counts.py audit
"$PYTHON" -B framework_src/check_example.py
"$PYTHON" -B figure_checks/verify.py --supplement .
"$PYTHON" -B figure_checks/check_satsuma.py data/raw/sc2026/scores.csv
"$PYTHON" -B figure_checks/check_pairs.py
"$PYTHON" -B figure_checks/check_disclosures.py .
"$PYTHON" -B figure_checks/verify_table.py .
cmp satsuma_src/framework.svg plots/satsuma_detail.svg
"$PYTHON" -B figure_checks/audit_svg.py plots/satsuma_detail.svg satsuma_src/data.json
"$PYTHON" -B figure_checks/recheck.py .
"$PYTHON" -B par2/check_witnesses.py --root .
"$PYTHON" -B excess.py
"$PYTHON" -B experiments/check_tight.py
echo "PASS figure checks"
