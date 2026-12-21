.PHONY: install test bench verify dlp-check docker-build docker-run clean

PYTHON ?= python3
IMAGE_NAME ?= everward/contextos-benchmarks:4.0.0
export WORKLOAD_CLASS := research_open

install:
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e ".[dev]"

test:
	pytest -v

bench:
	$(PYTHON) run_all.py

verify:
	$(PYTHON) run_all.py --verify-reproducibility

dlp-check:
	$(PYTHON) -c "import json, sys; from pathlib import Path; from benchmarks.dlp_audit import audit_directory_for_leaks; r = audit_directory_for_leaks(Path('.')); print(json.dumps(r, indent=2)); sys.exit(0 if r['passed'] else 1)"

docker-build:
	docker build -t $(IMAGE_NAME) .

docker-run:
	docker run --rm $(IMAGE_NAME)

clean:
	rm -rf work/ .pytest_cache/ build/ dist/ *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
