PYTHON ?= python
HOST ?= pc2

.PHONY: verify test full live-verify live-verify-native live-smoke figures archive-pdf
verify:
	$(PYTHON) -B run.py verify
test:
	cd code && $(PYTHON) -B -m unittest discover -s tests -q
full:
	$(PYTHON) -B run.py full
live-verify:
	$(PYTHON) -B replicate.py verify
live-verify-native:
	$(PYTHON) -B replicate.py verify-native
live-smoke:
	$(PYTHON) -B replicate.py smoke --host $(HOST)
figures:
	$(PYTHON) -B experiments/plots.py --out scratch/figs --formats pdf svg png --dpi 300
archive-pdf:
	latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
