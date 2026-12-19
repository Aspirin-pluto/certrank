PYTHON ?= python
HOST ?= pc2

.PHONY: test verify full reproduce reproduce-full live-verify live-verify-native live-smoke figures pdf clean

# 62 unit tests, no network.
test:
	cd code && $(PYTHON) -m unittest discover -s tests -q

# Input hashes, released-panel checks, stored certificates, tests and static checks.
verify:
	$(PYTHON) run.py verify

# verify, plus rebuild of every deterministic table (C++17 compiler; takes minutes).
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

# Redraw the nine figures from the shipped results.
figures:
	$(PYTHON) experiments/plots.py --out scratch/figs --formats pdf svg png --dpi 300

# Requires a full TeX Live installation (Overleaf works without one).
pdf:
	cd sat2027 && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.is_dir()]"
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in (pathlib.Path('scratch'), pathlib.Path('build')) if p.exists()]"
	$(PYTHON) -c "import pathlib; [p.unlink() for p in pathlib.Path('sat2027').glob('main.*') if p.suffix in {'.aux', '.log', '.out', '.toc', '.bbl', '.blg', '.fls', '.fdb_latexmk'}]"

# Single-checkpoint PAR-2 experiments, independent of the fixed-archive pipeline.
.PHONY: demo rank-replay
demo:
	$(PYTHON) -B rank_reversal/demo.py

rank-replay:
	$(PYTHON) -B rank_reversal/run.py --workers 4
