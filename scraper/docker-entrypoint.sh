#!/usr/bin/env bash
# Scrapyd container entrypoint: start Scrapyd, deploy the project egg, stay up.
set -euo pipefail

mkdir -p /app/.scrapyd/eggs /app/.scrapyd/dbs /app/.scrapyd/logs

echo "[scraper] starting Scrapyd..."
scrapyd &
SCRAPYD_PID=$!

echo "[scraper] waiting for Scrapyd API..."
for _ in $(seq 1 30); do
	if curl -sf http://127.0.0.1:6800/daemonstatus.json >/dev/null; then
		break
	fi
	sleep 1
done

echo "[scraper] deploying project egg..."
scrapyd-deploy rabbit -p rabbit || echo "[scraper] deploy failed (will retry on next start)"

echo "[scraper] spiders:"
curl -sf "http://127.0.0.1:6800/listspiders.json?project=rabbit" || true
echo

# Hand control back to Scrapyd (PID 1 semantics via wait).
wait "$SCRAPYD_PID"
