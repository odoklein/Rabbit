#!/usr/bin/env bash
# Daily PostgreSQL backup with retention + optional S3-compatible upload.
set -euo pipefail

RABBIT_HOME="${RABBIT_HOME:-/opt/rabbit}"
# Load env if not already provided by systemd EnvironmentFile
[[ -f "$RABBIT_HOME/.env" ]] && set -a && . "$RABBIT_HOME/.env" && set +a

BACKUP_DIR="${BACKUP_DIR:-$RABBIT_HOME/backups}"
RETENTION="${BACKUP_RETENTION_DAYS:-30}"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$BACKUP_DIR/rabbit-$STAMP.sql.gz"

mkdir -p "$BACKUP_DIR"

echo "[backup] dumping database to $OUT"
docker compose -f "$RABBIT_HOME/docker-compose.yml" exec -T postgres \
	pg_dump -U "${POSTGRES_USER:-rabbit}" -d "${POSTGRES_DB:-rabbit}" | gzip > "$OUT"

echo "[backup] pruning backups older than ${RETENTION} days"
find "$BACKUP_DIR" -name 'rabbit-*.sql.gz' -mtime "+${RETENTION}" -delete

# Optional upload to S3-compatible storage (requires aws cli or mc; skipped if unset)
if [[ -n "${S3_BUCKET:-}" ]]; then
	if command -v aws >/dev/null; then
		echo "[backup] uploading to s3://$S3_BUCKET"
		AWS_ACCESS_KEY_ID="$S3_ACCESS_KEY" AWS_SECRET_ACCESS_KEY="$S3_SECRET_KEY" \
			aws --endpoint-url "${S3_ENDPOINT:-https://s3.amazonaws.com}" \
			s3 cp "$OUT" "s3://$S3_BUCKET/$(basename "$OUT")"
	else
		echo "[backup] S3_BUCKET set but 'aws' CLI not installed — skipping upload" >&2
	fi
fi

echo "[backup] done: $OUT"
