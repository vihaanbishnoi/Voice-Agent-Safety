PYTHON ?= python

.PHONY: run test benchmark evaluate install
run:
	$(PYTHON) -m src.demo
test:
	$(PYTHON) -m pytest
benchmark:
	$(PYTHON) benchmarks/benchmark.py
evaluate:
	$(PYTHON) benchmarks/evaluate.py
install:
	$(PYTHON) -m pip install -r requirements.txt
