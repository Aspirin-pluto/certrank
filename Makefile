PYTHON ?= python

.PHONY: test reproduce reproduce-full audit summarize figures clock-smoke clock pdf clean

# 62 unit tests, no network.
test:
	cd code && $(PYTHON) -m unittest discover -s tests -q

# 63 reported checks against the shipped results (fast).
reproduce:
	$(PYTHON) experiments/reproduce.py

# 76 checks; also rebuilds every deterministic table in a temporary directory.
reproduce-full:
	$(PYTHON) experiments/reproduce.py --full

# Full fixed-panel audit, then its summary (written to scratch/full).
audit:
	$(PYTHON) experiments/audit.py --out scratch/full

summarize:
	$(PYTHON) experiments/summarize.py scratch/full

# Redraw the six figures from the shipped results into scratch/figs.
figures:
	$(PYTHON) experiments/plots.py --out scratch/figs

# Fresh timing observations; never overwrite the shipped tables.
clock-smoke:
	$(PYTHON) experiments/bench_clock.py --smoke --out scratch/smoke_clock.csv

clock:
	$(PYTHON) experiments/bench_clock.py --out scratch/clock.csv

# Requires a full TeX Live installation (Overleaf works without one).
pdf:
	cd sat2027 && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.is_dir()]"
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in (pathlib.Path('scratch'), pathlib.Path('build')) if p.exists()]"
	$(PYTHON) -c "import pathlib; [p.unlink() for p in pathlib.Path('sat2027').glob('main.*') if p.suffix in {'.aux', '.log', '.out', '.toc', '.bbl', '.blg', '.fls', '.fdb_latexmk'}]"
