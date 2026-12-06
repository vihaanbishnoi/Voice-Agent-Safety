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

.PHONY: review semantic-check semantic-evaluate queue-benchmark package
review:
	$(PYTHON) scripts/build_review_sheet.py
semantic-check:
	$(PYTHON) scripts/verify_model_runtime.py
semantic-evaluate: semantic-check
	$(PYTHON) benchmarks/evaluate_multiturn.py --model qwen3:4b --resume --review-labels data/evaluation/multiturn_v1/reviewer_labels.json
queue-benchmark:
	$(PYTHON) benchmarks/queue_load.py
package:
	$(PYTHON) scripts/check_submission.py
	$(PYTHON) scripts/submission_receipt.py
