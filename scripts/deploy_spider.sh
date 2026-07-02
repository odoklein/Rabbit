#!/usr/bin/env bash
# Build and deploy the Scrapy project egg to the host Scrapyd instance.
set -euo pipefail

RABBIT_HOME="${RABBIT_HOME:-/opt/rabbit}"
VENV="${SCRAPER_VENV:-$RABBIT_HOME/scraper/.venv}"

cd "$RABBIT_HOME/scraper"

if [[ ! -d "$VENV" ]]; then
	echo "[deploy-spider] scraper venv not found at $VENV — run deploy.sh first" >&2
	exit 1
fi

# shellcheck disable=SC1091
source "$VENV/bin/activate"

echo "[deploy-spider] waiting for Scrapyd on 127.0.0.1:6800..."
for _ in $(seq 1 30); do
	if curl -sf http://127.0.0.1:6800/daemonstatus.json >/dev/null; then
		break
	fi
	sleep 1
done

echo "[deploy-spider] deploying project 'rabbit'..."
scrapyd-deploy rabbit -p rabbit

echo "[deploy-spider] spiders now available:"
curl -sf "http://127.0.0.1:6800/listspiders.json?project=rabbit" || true
echo
