# Maintenance & Operations

## Service map

| Component | Where | Manage with |
|-----------|-------|-------------|
| frontend, backend, postgres, caddy | Docker Compose | `docker compose ...` / `make` |
| Scrapyd (spiders) | host, systemd | `systemctl ... rabbit-scrapyd` |
| Nightly backup | host, systemd timer | `systemctl ... rabbit-backup.timer` |

## Health & monitoring

```bash
curl -k https://localhost/api/health     # db + scrapyd + proxy status
curl -k https://localhost/api/version
curl -k https://localhost/api/status     # detailed scrapyd daemon status
docker compose ps
systemctl status rabbit-scrapyd
```

`/api/health` is intentionally unauthenticated so external uptime monitors can poll it.

## Logs

```bash
make logs S=backend         # backend (JSON logs)
make logs S=caddy           # access logs
docker compose logs postgres
journalctl -u rabbit-scrapyd -f            # spider daemon
ls scraper/.scrapyd/logs/rabbit/gmaps/     # per-job spider logs
```

Application/scrape events are also written to the `logs` table and shown in the
**Logs** page of the UI. Log rotation is handled by `/etc/logrotate.d/rabbit`.

## Backups

- **Automatic**: nightly at 03:00 via `rabbit-backup.timer` → gzip `pg_dump` in
  `$BACKUP_DIR` (default `/opt/rabbit/backups`), pruned after `BACKUP_RETENTION_DAYS`
  (default 30). Optional S3 upload when `S3_BUCKET` is set.
- **Manual**: `make backup`
- **Restore**: `make restore F=/opt/rabbit/backups/rabbit-YYYYmmdd-HHMMSS.sql.gz`
- **Check the timer**: `systemctl list-timers rabbit-backup.timer`

## Security checklist

```bash
make audit           # ss -tlnp — confirm 8000/5432/6800 are on 127.0.0.1 only
sudo ufw status      # only 22, 80, 443 should be allowed
```

- Secrets live in `.env` (mode `600`, owned by `rabbit`). Never commit it.
- Rotate the admin password and JWT secret periodically.
- Caddy Basic Auth is the outer gate; app JWT/RBAC is the inner one.

## Scaling throughput

Throughput is bounded by CPU, memory, and **proxy quality**. Tune from
**Settings**:

- `concurrency` → Scrapy `CONCURRENT_REQUESTS` (more parallel place lookups)
- `google_delay` → politeness delay (lower = faster, higher block risk)
- `workers` → Scrapyd spider processes / backend gunicorn workers

Rough targets: 2 vCPU ≈ 500/day, 4 ≈ 2k, 8 ≈ 5k, 16 ≈ 10k. Watch memory —
each Chromium context is heavy; keep `PLAYWRIGHT_MAX_CONTEXTS` sane.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Jobs stay `queued`/`failed` immediately | `systemctl status rabbit-scrapyd`; `curl 127.0.0.1:6800/daemonstatus.json`; re-run `make deploy-spider` |
| No results / lots of blocks | Proxy not set or low quality; check **Logs** for CAPTCHA/429; raise `google_delay` |
| Backend unhealthy | `make logs S=backend`; DB reachable? `.env` `DATABASE_URL` correct? |
| Frontend 502 in browser | `docker compose ps`; is `frontend`/`backend` up? Caddy logs |
| Emails empty | Emails aren't on Maps — they're best-effort scraped from each business website |
| Cert warning | Expected with self-signed TLS; set `RABBIT_DOMAIN` for a real cert |

## Restart everything

```bash
docker compose restart
sudo systemctl restart rabbit-scrapyd
```
