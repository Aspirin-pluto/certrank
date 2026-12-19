PYTHON ?= python
HOST ?= pc2

.PHONY: test verify full reproduce reproduce-full live-verify live-verify-native live-smoke figures pdf clean

# 62 unit tests, no network.
test:
	cd code && $(PYTHON) -m unittest discover -s tests -q

# Input hashes, released-panel checks, stored certificates, tests and static checks.
verify:
	$(PYTHON) run.py verify

# Rebuild the fixed-archive tables with C++17 and run the PAR-2 demo.
full:
	$(PYTHON) run.py full

reproduce: verify
reproduce-full: full

# Stored live evidence; verify-native also recomputes optima with C++17.
live-verify:
	$(PYTHON) replicate.py verify

live-verify-native:
	$(PYTHON) replicate.py verify-native

# Fresh measurements write only under scratch/.
live-smoke:
	$(PYTHON) replicate.py smoke --host $(HOST)

# Redraw the fixed-archive figures. For PAR-2 see rank_reversal/FIGURES.md.
figures:
	$(PYTHON) experiments/plots.py --out scratch/figs --formats pdf svg png --dpi 300

# The two studies have independent manuscript sources.
.PHONY: paper-check archive-pdf rank-smoke rank-figures
paper-check:
	$(PYTHON) -B sat2027/check.py

rank-smoke:
	$(PYTHON) -B rank_reversal/run.py --smoke --workers 2

rank-figures:
	PYTHON="$(PYTHON)" bash rank_reversal/check_figures.sh

archive-pdf:
	cd archive/fixed_archive && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

pdf:
	cd sat2027 && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.is_dir()]"
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in (pathlib.Path('scratch'), pathlib.Path('build')) if p.exists()]"
	$(PYTHON) -c "import pathlib; [p.unlink() for d in ('sat2027', 'archive/fixed_archive') for p in pathlib.Path(d).glob('main.*') if p.suffix in {'.aux', '.log', '.out', '.toc', '.bbl', '.blg', '.fls', '.fdb_latexmk', '.vtc', '.pdf'}]"

# Single-checkpoint PAR-2 experiments, independent of the fixed-archive pipeline.
.PHONY: demo rank-replay
demo:
	$(PYTHON) -B rank_reversal/demo.py

rank-replay:
	$(PYTHON) -B rank_reversal/run.py --workers 4
