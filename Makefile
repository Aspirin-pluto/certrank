PYTHON ?= python
HOST ?= pc2
ARCHIVE = archive/fixed_archive

.PHONY: paper-check demo summary pdf rank-smoke rank-figures rank-replay
paper-check:
	$(PYTHON) -B sat2027/check.py

demo:
	$(PYTHON) -B rank_reversal/example_291/read.py
	$(PYTHON) -B rank_reversal/demo.py

summary:
	$(PYTHON) -B rank_reversal/experiments/fixed_summary.py

pdf:
	cd sat2027 && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

rank-smoke:
	$(PYTHON) -B rank_reversal/run.py --smoke --workers 2

rank-figures:
	PYTHON="$(PYTHON)" bash rank_reversal/check_figures.sh

rank-replay:
	$(PYTHON) -B rank_reversal/run.py --workers 4

# Retain the original verification and measurement commands.
.PHONY: verify full test reproduce reproduce-full live-verify live-verify-native live-smoke figures archive-pdf clean
verify:
	$(PYTHON) -B run.py verify

full:
	$(PYTHON) -B run.py full

reproduce: verify
reproduce-full: full

test live-verify live-verify-native live-smoke figures archive-pdf:
	$(MAKE) -C $(ARCHIVE) PYTHON="$(PYTHON)" HOST="$(HOST)" $@

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.is_dir()]"
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in (pathlib.Path('scratch'), pathlib.Path('build'), pathlib.Path('archive/fixed_archive/scratch'), pathlib.Path('archive/fixed_archive/build')) if p.exists()]"
	$(PYTHON) -c "import pathlib; [p.unlink() for d in ('sat2027', 'archive/fixed_archive') for p in pathlib.Path(d).glob('main.*') if p.suffix in {'.aux', '.log', '.out', '.toc', '.bbl', '.blg', '.fls', '.fdb_latexmk', '.vtc', '.pdf'}]"
