PY ?= python
.PHONY: test tables tables-extra boards pdf clean

# 48 unit tests, no network.
test:
	cd code && $(PY) -m unittest discover -s tests -q

# Every analysis behind Tables 1-6 of the manuscript (seconds each).
tables:
	cd code && $(PY) experiments/share_reversals_2023.py
	cd code && $(PY) experiments/real_hetero.py
	cd code && $(PY) experiments/strict_cap_control.py
	cd code && $(PY) experiments/stats_paired.py
	cd code && $(PY) experiments/union_tightness.py
	cd code && $(PY) experiments/control_nosignal.py --year 2022 --A Kissat_MAB-HyWalk --B kissat_pre
	cd code && $(PY) experiments/control_nosignal.py --year 2023 --A SBVA-sbva_cadical --B Kissat_MAB_prop
	cd code && $(PY) experiments/control_nosignal.py --year 2024 --A hKis-bva --B Kissat_MAB_ESA
	cd code && $(PY) experiments/ablation_ordering.py --year 2022 --A Kissat_MAB-HyWalk --B kissat_pre
	cd code && $(PY) experiments/ablation_ordering.py --year 2023 --A SBVA-sbva_cadical --B Kissat_MAB_prop
	cd code && $(PY) experiments/ablation_ordering.py --year 2024 --A hKis-bva --B Kissat_MAB_ESA
	cd code && $(PY) experiments/corr_caps.py --year 2022 --scenarios 20
	cd code && $(PY) experiments/corr_caps.py --year 2023 --scenarios 20
	cd code && $(PY) experiments/corr_caps.py --year 2024 --scenarios 20

# The remaining experiments: hardness domains, calibration, overhead.
tables-extra:
	cd code && $(PY) experiments/ip_domain.py
	cd code && $(PY) experiments/mip_domain.py
	cd code && $(PY) experiments/r3sat_domain.py
	cd code && $(PY) experiments/learn_runner.py
	cd code && $(PY) experiments/wallclock_overhead.py
	cd code && $(PY) experiments/runner.py
	cd code && $(PY) experiments/consolidate.py

# The three instance boards the analyses above read (the shipped CSVs).
boards:
	cd code && $(PY) experiments/real_runner.py --year 2022 --A Kissat_MAB-HyWalk --B kissat_pre --n 80 --scenarios 20 --inst_seed 0 --out results/real_board_2022_v5.csv
	cd code && $(PY) experiments/real_runner.py --year 2023 --A SBVA-sbva_cadical --B Kissat_MAB_prop --n 80 --scenarios 20 --inst_seed 0 --out results/real_board_2023_v4.csv
	cd code && $(PY) experiments/real_runner.py --year 2024 --A hKis-bva --B Kissat_MAB_ESA --n 80 --scenarios 20 --inst_seed 0 --out results/real_board_2024_v4.csv

# Requires a TeX Live installation (Overleaf works without one).
pdf:
	cd paper && pdflatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
	cd paper && pdflatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null

clean:
	$(PY) -c "import pathlib, shutil; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.is_dir()]"
	$(PY) -c "import pathlib; [p.unlink() for p in pathlib.Path('paper').glob('main.*') if p.suffix in {'.aux', '.log', '.out', '.toc'}]"
