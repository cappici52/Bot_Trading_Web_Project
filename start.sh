#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  "${PYTHON:-python3}" -m venv .venv
fi
.venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else "Python 3.12 or later is required.")'
if [ "${1:-}" = "--setup" ] || [ ! -f .venv/paper-desk-installed ]; then
  .venv/bin/python -m pip install -r requirements.txt -c requirements.lock
  touch .venv/paper-desk-installed
fi

(
  cd web
  if [ "${1:-}" = "--setup" ] || [ ! -f node_modules/.package-lock.json ]; then
    npm ci --no-audit --no-fund
  fi
  npm run build
)

if [ "${1:-}" = "--phase98" ]; then
  printf 'Open http://127.0.0.1:8799/ in your browser.\n'
  exec .venv/bin/python -m server.phase98
fi
if [ "${1:-}" = "--phase35" ]; then
  printf 'Open http://127.0.0.1:8798/ in your browser.\n'
  exec .venv/bin/python -m server.phase35
fi
if [ "${1:-}" = "--phase30" ]; then
  printf 'Open http://127.0.0.1:8793/ in your browser.\n'
  exec .venv/bin/python -m server.phase30
fi
if [ "${1:-}" = "--phase29" ]; then
  printf 'Open http://127.0.0.1:8792/ in your browser.\n'
  exec .venv/bin/python -m server.phase29
fi
if [ "${1:-}" = "--phase28" ]; then
  .venv/bin/python -c 'import psutil' || .venv/bin/python -m pip install -r requirements-phase28.txt -c requirements.lock
  printf 'Open http://127.0.0.1:8791/ in your browser.\n'
  exec .venv/bin/python -m server.phase28
fi
if [ "${1:-}" = "--phase27" ]; then
  printf 'Open http://127.0.0.1:8790/ in your browser.\n'
  exec .venv/bin/python -m server.phase27
fi
if [ "${1:-}" = "--phase26" ]; then
  .venv/bin/python -c 'import xgboost,lightgbm,sklearn' || .venv/bin/python -m pip install -r requirements-phase25.txt -c requirements.lock
  printf 'Open http://127.0.0.1:8789/ in your browser.\n'
  exec .venv/bin/python -m server.phase26
fi
if [ "${1:-}" = "--phase25" ]; then
  .venv/bin/python -c 'import xgboost,lightgbm,sklearn' || .venv/bin/python -m pip install -r requirements-phase25.txt -c requirements.lock
  printf 'Open http://127.0.0.1:8788/ in your browser.\n'
  exec .venv/bin/python -m server.phase25
fi
if [ "${1:-}" = "--phase24" ]; then
  printf 'Open http://127.0.0.1:8787/ in your browser.\n'
  exec .venv/bin/python -m server.phase24
fi
if [ "${1:-}" = "--phase23" ]; then
  printf 'Open http://127.0.0.1:8786/ in your browser.\n'
  exec .venv/bin/python -m server.phase23
fi
if [ "${1:-}" = "--phase22" ]; then
  printf 'Open http://127.0.0.1:8785/ in your browser.\n'
  exec .venv/bin/python -m server.phase22
fi
if [ "${1:-}" = "--phase21" ]; then
  printf 'Open http://127.0.0.1:8784/ in your browser.\n'
  exec .venv/bin/python -m server.phase21
fi
if [ "${1:-}" = "--phase20" ]; then
  printf 'Open http://127.0.0.1:8783/ in your browser.\n'
  exec .venv/bin/python -m server.phase20
fi
if [ "${1:-}" = "--phase19" ]; then
  printf 'Open http://127.0.0.1:8782/ in your browser.\n'
  exec .venv/bin/python -m server.phase19
fi
if [ "${1:-}" = "--phase18" ]; then
  printf 'Open http://127.0.0.1:8781/ in your browser.\n'
  exec .venv/bin/python -m server.phase18
fi
if [ "${1:-}" = "--phase17" ]; then
  printf 'Open http://127.0.0.1:8780/ in your browser.\n'
  exec .venv/bin/python -m server.phase17
fi
if [ "${1:-}" = "--phase16" ]; then
  .venv/bin/python -c 'import lightgbm, sklearn' || .venv/bin/python -m pip install -r requirements-experiment.txt -c requirements.lock
  printf 'Open http://127.0.0.1:8779/ in your browser.\n'
  exec .venv/bin/python -m server.phase16
fi
port=8765
if [ "${1:-}" = "--phase15" ]; then
  port=8778
  export PAPER_DB="$PWD/data/phase15.sqlite3"
fi
printf 'Open http://127.0.0.1:%s/ in your browser.\n' "$port"
exec .venv/bin/python -m uvicorn server.main:app --host 127.0.0.1 --port "$port" --no-access-log
