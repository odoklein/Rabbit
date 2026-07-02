#!/usr/bin/env bash
# Backend container entrypoint: wait for DB, migrate, seed, then serve.
set -euo pipefail

echo "[entrypoint] waiting for database..."
python - <<'PY'
import time, sys
from sqlalchemy import create_engine, text
from app.config import settings
for i in range(60):
    try:
        create_engine(settings.database_url).connect().execute(text("SELECT 1"))
        print("[entrypoint] database is up")
        sys.exit(0)
    except Exception as e:  # noqa: BLE001
        print(f"[entrypoint] db not ready ({i}): {e}")
        time.sleep(2)
sys.exit("[entrypoint] database never became ready")
PY

echo "[entrypoint] running migrations..."
alembic upgrade head

echo "[entrypoint] seeding..."
python -m app.seed

WORKERS="${WORKERS:-2}"
echo "[entrypoint] starting uvicorn with ${WORKERS} worker(s)..."
exec gunicorn app.main:app \
    -k uvicorn.workers.UvicornWorker \
    -w "${WORKERS}" \
    -b 0.0.0.0:8000 \
    --access-logfile - \
    --error-logfile -
