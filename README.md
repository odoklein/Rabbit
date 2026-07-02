# 🐇 Rabbit — Self-Hosted Lead-Generation Scraping Platform

Rabbit scrapes public business listings (Google Maps) at scale and gives you a
modern web UI to launch jobs, browse/filter/export the collected companies,
watch stats, and manage settings and users — all self-hosted on a single VPS.

> **⚖️ Compliance — read this.** Scraping Google Maps violates Google's Terms of
> Service, and collecting business contact data for outreach can trigger GDPR,
> CAN-SPAM, and local marketing laws depending on where you and your leads are.
> The data source and proxy are configurable in `.env` and never hardcoded — the
> legal and ToS risk of operating this software is yours. Use it responsibly and
> only where you are permitted to.

---

## Architecture

```
Internet ─▶ Caddy (:80/:443, TLS + Basic Auth)   ← the only exposed ports
                ├─▶ Frontend (React, nginx)
                └─▶ /api/* ─▶ FastAPI backend (127.0.0.1:8000)
                                 ├─▶ PostgreSQL 16 (127.0.0.1:5432, docker)
                                 └─▶ Scrapyd (127.0.0.1:6800, host/systemd)
                                          └─▶ Scrapy + Playwright/Chromium
                                                   └─▶ Residential proxy ─▶ Google Maps
```

- **Docker Compose**: `frontend`, `backend`, `postgres`, `caddy`
- **Host / systemd**: `Scrapyd` (spider daemon) + nightly backup timer
- **Only ports 80 & 443 are public** (UFW). `8000`, `5432`, `6800` bind to localhost.

## Stack

| Layer     | Tech |
|-----------|------|
| Backend   | FastAPI · SQLAlchemy 2 · Alembic · Pydantic · Gunicorn/Uvicorn |
| Database  | PostgreSQL 16 |
| Scraper   | Scrapy · scrapy-playwright · Playwright/Chromium · Scrapyd |
| Frontend  | React · TypeScript · Vite · TailwindCSS · TanStack Query/Table · React Hook Form · Recharts · Lucide |
| Proxy     | Caddy (automatic HTTPS / internal TLS, Basic Auth) |
| Runtime   | Docker Compose + systemd |

## Two ways to run

- **Dokploy-managed (recommended if the host runs Dokploy)** — deploy
  `docker-compose.dokploy.yml` as a Dokploy Compose app; Traefik handles HTTPS,
  Scrapyd runs as a container. See **[docs/DOKPLOY.md](docs/DOKPLOY.md)**.
- **Standalone** — `sudo bash deploy.sh` provisions everything with its own Caddy
  + host systemd Scrapyd (needs ports 80/443 free). See below / `docs/INSTALL.md`.

## Quick start (standalone, fresh Ubuntu 22.04 / 24.04)

```bash
git clone <your-repo> /opt/rabbit      # or copy the files to /opt/rabbit
cd /opt/rabbit
sudo bash deploy.sh                     # installs everything, prints credentials
```

`deploy.sh` is idempotent. When it finishes it prints your **admin login** and
**Caddy Basic Auth** credentials (also saved in `.env`). Open `https://<server-ip>/`
and accept the self-signed certificate (or set `RABBIT_DOMAIN` for a real cert).

Nothing else needs manual installation — only editing `.env` is optional.

## Features

- **Dashboard** — total companies, today's scrapes, running/failed jobs, success
  rate, proxy status; companies/day, jobs/day, success-rate and response-time charts.
- **Jobs** — create (keyword, location, language, country, max results, proxy,
  concurrency, timeout) and Start / Pause / Resume / Cancel / Duplicate.
- **Results** — TanStack table with every field, pagination, sorting, search,
  filters, column visibility, bulk delete, and CSV / Excel / JSON export.
- **Search** — faceted filters (country, city, keyword, category, has phone /
  website / email, rating, reviews, date).
- **Company detail** — address, coordinates, website, emails, phones, opening
  hours, Google Maps URL, raw JSON, history.
- **Statistics** — daily/weekly/monthly jobs, companies collected, success rate,
  avg duration, proxy usage, most-searched keywords.
- **Settings** — concurrency, timeout, retries, proxy URL + rotation, Google
  delay, Playwright headless, user agent, workers, export format.
- **Users** — admin / operator / viewer roles with password auth (JWT).
- **REST API** — documented at `/api/docs`.

## Common operations

```bash
make ps            # container status
make logs S=backend
make migrate       # apply migrations
make deploy-spider # redeploy the spider to Scrapyd
make backup        # database backup now
make audit         # verify only 80/443 are listening publicly
```

## Docs

- [docs/INSTALL.md](docs/INSTALL.md) — detailed installation & configuration
- [docs/UPDATE.md](docs/UPDATE.md) — updating to a new version
- [docs/MAINTENANCE.md](docs/MAINTENANCE.md) — backups, logs, scaling, troubleshooting
- [docs/API.md](docs/API.md) — REST API reference

## Performance (rough guidance, proxy-dependent)

| vCPU | Companies/day |
|------|---------------|
| 2    | ~500 |
| 4    | ~2,000 |
| 8    | ~5,000 |
| 16   | ~10,000 |

Tune via **Settings → concurrency / delay / workers**. Proxy quality dominates
real throughput and success rate.
