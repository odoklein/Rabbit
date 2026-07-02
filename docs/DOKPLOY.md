# Deploying Rabbit with Dokploy

Rabbit runs as a **Docker Compose application** managed by Dokploy. Dokploy's
Traefik handles HTTPS and routing, so the standalone Caddy is not used in this
mode. Scrapyd runs as a container (`scraper`) inside the stack.

```
Internet ─▶ Dokploy Traefik (:80/:443, TLS + optional Basic Auth)
                └─▶ frontend (nginx)  ── single ingress
                       ├─ serves the React SPA
                       └─ proxies /api → backend:8000
                                     ├─▶ postgres:5432
                                     └─▶ scraper:6800  (Scrapyd + Playwright)
```

Compose file: **`docker-compose.dokploy.yml`** (not the standalone `docker-compose.yml`).

## Prerequisites

- A server with Dokploy already installed (Traefik owns 80/443).
- This repository pushed to a Git provider (GitHub/GitLab/Gitea) **or** available
  to Dokploy locally.
- Optional: a domain/subdomain pointed at the server for a real Let's Encrypt cert.

## Steps

### 1. Create the application
- Dokploy → **Create Project** → **Create Service** → **Compose**.
- Source: your Git repo (branch `main`), **Compose Path**: `docker-compose.dokploy.yml`.

### 2. Set environment variables
In the app's **Environment** tab, paste the keys from `.env.example` and fill in
real values. At minimum set/generate:

| Key | Notes |
|-----|-------|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | DB credentials |
| `DATABASE_URL` | `postgresql+psycopg://<user>:<pass>@postgres:5432/<db>` |
| `JWT_SECRET` | long random string |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | seed admin login |
| `PROXY_URL` | residential proxy (recommended for real scraping) |

Notes:
- `DATABASE_HOST_URL` and `SCRAPYD_URL` are set automatically in the compose file
  (internal service names), so you don't need them here.
- No `BASIC_AUTH_*` needed — Basic Auth (if wanted) is a Traefik middleware (step 4).

### 3. Add the domain (routing)
- App → **Domains** → **Add Domain**.
- **Service**: `frontend`  **Port**: `80`.
- **Host**: your domain (e.g. `rabbit.example.com`) — enable **HTTPS/Let's Encrypt**.
- **No domain yet?** You can still deploy; reach it via the server IP over
  Traefik's self-signed cert, or add the domain later. (Traefik routes cleanest
  with a real host name — add one when you can.)

### 4. (Optional) Basic Auth
- App → **Advanced** → **Middlewares** (or a `traefik` Basic Auth middleware) and
  attach it to the domain. The app also enforces its own JWT/RBAC login regardless.

### 5. Deploy
- Click **Deploy**. Dokploy builds `backend`, `frontend`, `scraper` and starts
  `postgres`.
- The backend container auto-runs Alembic migrations + seeds the admin user.
- The scraper container starts Scrapyd and auto-deploys the `gmaps` spider.

### 6. Verify
- Open your domain / server IP → log in with the admin credentials.
- **Settings** → set your proxy, concurrency, delay.
- **Jobs** → create a small job and watch results appear.

## Updating

Push to your Git branch → Dokploy **Redeploy** (or enable auto-deploy on push).
Migrations run automatically on backend start; the spider is redeployed on
scraper start.

## Data & backups

- Postgres data lives in the `pgdata` volume (managed by Dokploy).
- Use Dokploy's built-in **Backups** for the Postgres service, or run
  `scripts/backup.sh` against the `postgres` container.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| 502 from Traefik | Is `frontend` healthy? Is the Domain pointed at `frontend:80`? |
| `/api/*` 502 | `backend` healthy? Check its logs in Dokploy |
| Jobs never run | `scraper` container logs; `curl http://scraper:6800/daemonstatus.json` from the backend container |
| No results / blocks | Set a residential `PROXY_URL`; check the **Logs** page for CAPTCHA/consent |
| Emails empty | Emails aren't on Maps — best-effort from each business website |

## Standalone (non-Dokploy) mode

On a host **without** Dokploy, use the standalone path instead: `sudo bash deploy.sh`
with `docker-compose.yml` (own Caddy + host systemd Scrapyd). See `docs/INSTALL.md`.
