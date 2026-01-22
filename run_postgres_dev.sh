#!/usr/bin/env bash
set -euo pipefail

# Run MiniShop locally with PostgreSQL (development)
# Usage:
#   chmod +x run_postgres_dev.sh
#   ./run_postgres_dev.sh
#
# Requirements:
#   - A running PostgreSQL instance
#   - DATABASE_URL set, e.g.:
#       export DATABASE_URL="postgresql://USER:PASSWORD@HOST:5432/DBNAME"
#
# Optional (recommended):
#   Put your variables in ./dev_postgres.env and this script will load them.

ENV_FILE="./dev_postgres.env"
if [ -f "$ENV_FILE" ]; then
  set -a
  source "$ENV_FILE"
  set +a
fi

# ---- Required basics ----
: "${SECRET_KEY:=change_me_to_a_long_random_string}"
: "${FLASK_DEBUG:=1}"
: "${DB_BACKEND:=postgres}"
: "${BASE_URL:=http://127.0.0.1:5000}"

# ---- PostgreSQL ----
: "${DATABASE_URL:?Missing DATABASE_URL. Example: postgresql://USER:PASSWORD@HOST:5432/DBNAME}"

export SECRET_KEY FLASK_DEBUG DB_BACKEND BASE_URL DATABASE_URL

echo "== MiniShop (PostgreSQL dev) =="
echo "DB_BACKEND=$DB_BACKEND"
echo "DATABASE_URL=$DATABASE_URL"
echo "BASE_URL=$BASE_URL"
echo "FLASK_DEBUG=$FLASK_DEBUG"
echo

python app.py
