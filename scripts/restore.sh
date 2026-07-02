#!/usr/bin/env bash
# Restore the database from a gzipped pg_dump file.
#   scripts/restore.sh /opt/rabbit/backups/rabbit-YYYYmmdd-HHMMSS.sql.gz
set -euo pipefail

RABBIT_HOME="${RABBIT_HOME:-/opt/rabbit}"
[[ -f "$RABBIT_HOME/.env" ]] && set -a && . "$RABBIT_HOME/.env" && set +a

FILE="${1:-}"
if [[ -z "$FILE" || ! -f "$FILE" ]]; then
	echo "usage: restore.sh <backup.sql.gz>" >&2
	exit 1
fi

echo "[restore] WARNING: this overwrites the current database."
read -rp "Type 'yes' to continue: " confirm
[[ "$confirm" == "yes" ]] || { echo "aborted"; exit 1; }

echo "[restore] restoring from $FILE"
gunzip -c "$FILE" | docker compose -f "$RABBIT_HOME/docker-compose.yml" exec -T postgres \
	psql -U "${POSTGRES_USER:-rabbit}" -d "${POSTGRES_DB:-rabbit}"

echo "[restore] done"
