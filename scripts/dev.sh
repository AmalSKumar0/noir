#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DEBUG=True DATABASE_URL= PSQL_HOST= REDIS_URL= REDIS_HOST=
export BACKEND_BASE_URL=http://127.0.0.1:8000 FRONTEND_BASE_URL=http://127.0.0.1:3000
export ALLOWED_HOSTS=localhost,127.0.0.1 CORS_ALLOWED_ORIGINS="$FRONTEND_BASE_URL" CSRF_TRUSTED_ORIGINS="$FRONTEND_BASE_URL"
export VITE_API_BASE_URL="$BACKEND_BASE_URL" VITE_APP_URL="$FRONTEND_BASE_URL"
export NOIR_SQLITE_PATH="$PWD/backend/dev.sqlite3"
export TMPDIR="${TMPDIR:-/tmp}"
export SQLITE_TMPDIR="${SQLITE_TMPDIR:-$TMPDIR}"
py=backend/venv/bin/python
if [[ ! -x "$py" ]]; then
  python3 -m venv backend/venv
  "$py" -m pip install -r backend/requirements.txt
fi
[[ -x frontend/node_modules/.bin/vite ]] || npm --prefix frontend ci
"$py" backend/manage.py migrate --noinput
PYTHONPATH="$PWD/backend" "$py" -m daphne -b 127.0.0.1 -p 8000 --application-close-timeout 5 backend.asgi:application &
api=$!
ui=''
trap 'kill "$api" ${ui:+"$ui"} 2>/dev/null || true' EXIT
trap 'exit 130' INT TERM
(cd frontend && exec node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 3000 --strictPort) &
ui=$!
wait -n "$api" "$ui"
