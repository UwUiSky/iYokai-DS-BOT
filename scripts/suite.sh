#!/usr/bin/env bash
# scripts/suite.sh — tutta la suite con un solo comando, su tutti i processori (circa 15 minuti con 4).
# Ogni processo crea e usa il suo database (iyokai_test_gw0, iyokai_test_gw1, …): serve solo PostgreSQL acceso.
# Uso: scripts/suite.sh [opzioni di pytest]   es. scripts/suite.sh --cov=core --cov=cogs   |   PROCESSI=2 scripts/suite.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
[[ -z "${PYTHON:-}" && -x .venv/bin/python ]] && PY=.venv/bin/python
exec env -u OWNER_ID -u MAIN_GUILD_ID QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}" \
    "$PY" -m pytest -q -n "${PROCESSI:-auto}" --dist loadfile -o console_output_style=count "$@"
