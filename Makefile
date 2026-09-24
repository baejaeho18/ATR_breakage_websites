PY ?= .venv/bin/python

.PHONY: setup lock test schema all
setup:
	python3 -m venv .venv
	.venv/bin/pip install --require-hashes -r requirements.lock
	cd parser && npm ci

lock:
	uv pip compile requirements.in --generate-hashes --python-version 3.11 -o requirements.lock

test:
	$(PY) -m pytest -q tests

schema:
	psql "$$ATR_PG_DSN" -v ON_ERROR_STOP=1 -f schema.sql

all:
	$(PY) -m atr_corpus all
