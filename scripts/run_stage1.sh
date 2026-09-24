#!/usr/bin/env bash
# Stage-1 run on the websec hub. Loads .env, then runs every step in order.
# Long steps (history on AdguardFilters, fetch-issues under the 5000 req/h limit)
# are resumable: re-running skips work already recorded in Postgres.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; [ -f .env ] && . ./.env; set +a
PY=${PY:-.venv/bin/python}

$PY -m atr_corpus init-db
$PY -m atr_corpus clone            # full clones, refuses shallow ones
$PY -m atr_corpus parse
$PY -m atr_corpus history          # blame + first_add
$PY -m atr_corpus refs
$PY -m atr_corpus fetch-issues "$@"
$PY -m atr_corpus extract
$PY -m atr_corpus seed
$PY -m atr_corpus report --out reports --top 50
