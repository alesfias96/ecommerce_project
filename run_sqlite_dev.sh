#!/usr/bin/env bash
set -euo pipefail

# Run MiniShop locally with SQLite (development)
# Usage:
#   chmod +x run_sqlite_dev.sh
#   ./run_sqlite_dev.sh
#
# Optional (recommended):
#   Put your variables in ./dev.env and this script will load them.

if [ -f "./dev.env" ]; then
  set -a
  source ./dev.env
  set +a
fi

# ---- Required basics ----
: "${SECRET_KEY:=change_me_to_a_long_random_string}"
: "${FLASK_DEBUG:=1}"
: "${DB_BACKEND:=sqlite}"
: "${SQLITE_PATH:=store.db}"
: "${BASE_URL:=http://127.0.0.1:5000}"

export SECRET_KEY FLASK_DEBUG DB_BACKEND SQLITE_PATH BASE_URL

echo "== MiniShop (SQLite dev) =="
echo "DB_BACKEND=$DB_BACKEND"
echo "SQLITE_PATH=$SQLITE_PATH"
echo "BASE_URL=$BASE_URL"
echo "FLASK_DEBUG=$FLASK_DEBUG"
echo

python app.py
