PYTHON ?= python
HOST ?= pc2
ARCHIVE = archive/fixed_archive
WORKERS ?= 2

.PHONY: check rebuild-fixed benchmark rebuild-free rebuild-horizon rebuild-search
check:
	$(PYTHON) -B rank_reversal/run.py --verify-only
	$(PYTHON) -B sat2027/check.py
	$(PYTHON) -B rank_reversal/experiments/test_verifiers.py
	$(PYTHON) -B rank_reversal/figure_checks/test_selection.py

rebuild-fixed:
	$(PYTHON) -B rank_reversal/rebuild_fixed.py --workers $(WORKERS)

benchmark:
	OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 $(PYTHON) -B rank_reversal/experiments/measure_fixed.py

rebuild-free:
	$(PYTHON) -B rank_reversal/run.py --workers $(WORKERS)

rebuild-horizon:
	$(PYTHON) -B rank_reversal/run_horizon.py

rebuild-search:
	$(PYTHON) -B rank_reversal/run_two.py --workers $(WORKERS)
	$(PYTHON) -B rank_reversal/run_fold.py --workers $(WORKERS)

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

rank-replay: rebuild-free

# Retain the original verification and measurement commands.
.PHONY: verify full archive-full archive-verify archive-test archive-figures test reproduce reproduce-full live-verify live-verify-native live-smoke figures archive-pdf clean
archive-verify:
	$(PYTHON) -B run.py verify

archive-full:
	$(PYTHON) -B run.py full

verify test: check
full: reproduce-full

reproduce: check
reproduce-full: check rebuild-fixed rebuild-free rebuild-horizon rebuild-search

figures: rank-figures
archive-test archive-figures:
	$(MAKE) -C $(ARCHIVE) PYTHON="$(PYTHON)" HOST="$(HOST)" $(@:archive-%=%)

live-verify live-verify-native live-smoke archive-pdf:
	$(MAKE) -C $(ARCHIVE) PYTHON="$(PYTHON)" HOST="$(HOST)" $@

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.is_dir()]"
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in (pathlib.Path('scratch'), pathlib.Path('build'), pathlib.Path('archive/fixed_archive/scratch'), pathlib.Path('archive/fixed_archive/build')) if p.exists()]"
	$(PYTHON) -c "import pathlib; [p.unlink() for d in ('sat2027', 'archive/fixed_archive') for p in pathlib.Path(d).glob('main.*') if p.suffix in {'.aux', '.log', '.out', '.toc', '.bbl', '.blg', '.fls', '.fdb_latexmk', '.vtc', '.pdf'}]"
