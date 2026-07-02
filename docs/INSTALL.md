# Installation

## Requirements

- Fresh **Ubuntu 22.04 or 24.04** VPS, root (or sudo) access
- 2+ vCPU, 4 GB+ RAM recommended (Playwright/Chromium is memory-hungry)
- Ports **80** and **443** reachable from the internet
- (Optional) a domain pointed at the server for automatic HTTPS
- (Optional) a residential proxy for reliable scraping

## 1. Get the code

```bash
sudo mkdir -p /opt/rabbit
sudo git clone <your-repo-url> /opt/rabbit   # or scp/rsync the files
cd /opt/rabbit
```

## 2. Run the provisioner

```bash
sudo bash deploy.sh
```

This installs Docker + compose, Node LTS, a Python venv with Playwright +
Chromium, creates the `rabbit` user, generates `.env` with random secrets,
builds and starts the Docker stack (which auto-runs DB migrations and seeds the
admin user), installs and starts the Scrapyd + backup systemd units, deploys the
spider, and configures UFW to expose only 22/80/443.

At the end it prints:

- **App admin** login (`admin@rabbit.local` + generated password)
- **Caddy Basic Auth** user + generated password

Both are stored in `/opt/rabbit/.env` (mode `600`).

## 3. First login

Open `https://<server-ip>/`. With no domain configured you'll get a self-signed
certificate — accept the browser warning. Enter the Basic Auth credentials, then
sign in with the admin account.

## 4. Configure scraping (recommended)

1. **Settings** → set your **Proxy URL** (e.g. `http://user:pass@gateway:port`),
   enable rotation, tune concurrency/delay.
2. **Users** → create operator/viewer accounts; change the admin password.
3. **Jobs** → create a small test job (e.g. keyword `coffee shops`, location
   `Berlin`, max 20) and watch it run.

## Configuration reference (`.env`)

| Key | Purpose |
|-----|---------|
| `RABBIT_DOMAIN` | Set to your domain for automatic Let's Encrypt HTTPS; blank = self-signed on the IP |
| `RABBIT_ACME_EMAIL` | Email for Let's Encrypt (used with `RABBIT_DOMAIN`) |
| `POSTGRES_*`, `DATABASE_URL`, `DATABASE_HOST_URL` | Database credentials/URLs |
| `JWT_SECRET`, `JWT_EXPIRE_MINUTES` | App auth |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Seed admin (created once) |
| `BASIC_AUTH_USER`, `BASIC_AUTH_HASH` | Caddy Basic Auth gate |
| `PROXY_URL`, `PROXY_ROTATION`, `CONCURRENCY`, `GOOGLE_DELAY`, … | Scraper defaults (also editable in the UI) |
| `BACKUP_DIR`, `BACKUP_RETENTION_DAYS`, `S3_*` | Backups |

## Switching to a real domain / HTTPS later

1. Point the domain's DNS `A` record at the server.
2. Edit `.env`: set `RABBIT_DOMAIN=rabbit.example.com`, `RABBIT_ACME_EMAIL=you@example.com`,
   and `CADDY_TLS=you@example.com`.
3. `docker compose restart caddy` — Caddy fetches a Let's Encrypt certificate.
