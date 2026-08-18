PYTHON ?= python

.PHONY: install run test lint fmt seed clean

install:
	$(PYTHON) -m pip install -e ".[dev]"

run:
	$(PYTHON) -m uvicorn app.main:app --reload --port 8000

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .

fmt:
	$(PYTHON) -m ruff format .

seed:
	$(PYTHON) -m app.seed

clean:
	rm -f incident_radar.db
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
