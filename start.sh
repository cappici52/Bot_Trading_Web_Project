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

printf '%s\n' 'Open http://127.0.0.1:8765 in your browser.'
exec .venv/bin/python -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --no-access-log
