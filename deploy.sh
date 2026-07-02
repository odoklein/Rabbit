#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Rabbit one-shot provisioner for a fresh Ubuntu 22.04/24.04 VPS.
# Idempotent: safe to re-run. Run as root:  sudo bash deploy.sh
#
# Installs Docker + compose, Node LTS, Python venv, Playwright/Chromium, creates
# the rabbit user + .env (random secrets), brings up the Docker stack, installs
# and starts Scrapyd + backup systemd units, deploys the spider, and locks the
# firewall down to 22/80/443.
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

RABBIT_HOME="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RABBIT_USER="rabbit"
log() { printf "\033[1;34m[deploy]\033[0m %s\n" "$*"; }
warn() { printf "\033[1;33m[deploy]\033[0m %s\n" "$*" >&2; }

[[ $EUID -eq 0 ]] || { echo "Please run as root (sudo bash deploy.sh)"; exit 1; }

# ── helper: set KEY=VALUE in .env (update or append) ─────────────────────────
set_env() {
	local key="$1" val="$2" file="$RABBIT_HOME/.env"
	if grep -q "^${key}=" "$file"; then
		# use | as sed delimiter; escape | and & in value
		local esc=${val//\\/\\\\}; esc=${esc//|/\\|}; esc=${esc//&/\\&}
		sed -i "s|^${key}=.*|${key}=${esc}|" "$file"
	else
		printf '%s=%s\n' "$key" "$val" >> "$file"
	fi
}

# ── 1. base packages ─────────────────────────────────────────────────────────
log "Installing base packages..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq \
	ca-certificates curl gnupg git ufw logrotate openssl \
	python3 python3-venv python3-pip build-essential libpq-dev >/dev/null

# ── 2. Docker + compose plugin ───────────────────────────────────────────────
if ! command -v docker >/dev/null; then
	log "Installing Docker..."
	curl -fsSL https://get.docker.com | sh
else
	log "Docker already present: $(docker --version)"
fi
if ! docker compose version >/dev/null 2>&1; then
	log "Installing docker compose plugin..."
	apt-get install -y -qq docker-compose-plugin >/dev/null || true
fi
systemctl enable --now docker >/dev/null 2>&1 || true

# ── 3. Node LTS ──────────────────────────────────────────────────────────────
if ! command -v node >/dev/null; then
	log "Installing Node.js LTS..."
	curl -fsSL https://deb.nodesource.com/setup_20.x | bash - >/dev/null
	apt-get install -y -qq nodejs >/dev/null
else
	log "Node already present: $(node --version)"
fi

# ── 4. rabbit user ───────────────────────────────────────────────────────────
if ! id "$RABBIT_USER" >/dev/null 2>&1; then
	log "Creating '$RABBIT_USER' user..."
	useradd --system --create-home --home-dir "/home/$RABBIT_USER" --shell /bin/bash "$RABBIT_USER"
fi
usermod -aG docker "$RABBIT_USER" 2>/dev/null || true

# ── 5. scraper venv + Playwright ─────────────────────────────────────────────
log "Setting up scraper virtualenv + Playwright (this can take a few minutes)..."
if [[ ! -d "$RABBIT_HOME/scraper/.venv" ]]; then
	python3 -m venv "$RABBIT_HOME/scraper/.venv"
fi
"$RABBIT_HOME/scraper/.venv/bin/pip" install --quiet --upgrade pip
"$RABBIT_HOME/scraper/.venv/bin/pip" install --quiet -r "$RABBIT_HOME/scraper/requirements.txt"
# Chromium + OS deps for Playwright
"$RABBIT_HOME/scraper/.venv/bin/python" -m playwright install --with-deps chromium >/dev/null

# ── 6. .env (generate secrets on first run) ──────────────────────────────────
if [[ ! -f "$RABBIT_HOME/.env" ]]; then
	log "Generating .env with random secrets..."
	cp "$RABBIT_HOME/.env.example" "$RABBIT_HOME/.env"

	DB_PASS="$(openssl rand -hex 16)"
	JWT="$(openssl rand -hex 32)"
	ADMIN_PASS="$(openssl rand -base64 12 | tr -d '/+=')"
	BASIC_PASS="$(openssl rand -base64 12 | tr -d '/+=')"

	set_env POSTGRES_PASSWORD "$DB_PASS"
	set_env DATABASE_URL "postgresql+psycopg://rabbit:${DB_PASS}@postgres:5432/rabbit"
	set_env DATABASE_HOST_URL "postgresql://rabbit:${DB_PASS}@127.0.0.1:5432/rabbit"
	set_env JWT_SECRET "$JWT"
	set_env ADMIN_PASSWORD "$ADMIN_PASS"

	# Caddy basic-auth hash (via the caddy image so we don't need caddy on host).
	# bcrypt hashes contain '$'; Docker Compose interpolates env_file values, so we
	# store the hash with '$' doubled ('$$') — Compose then passes the literal hash
	# to the Caddy container. (Only BASIC_AUTH_HASH needs this; other secrets are
	# hex/base64 without '$'.)
	log "Hashing Caddy basic-auth password..."
	BASIC_HASH="$(docker run --rm caddy:2-alpine caddy hash-password --plaintext "$BASIC_PASS" | tr -d '\r')"
	set_env BASIC_AUTH_HASH "${BASIC_HASH//\$/\$\$}"

	# TLS mode: internal (self-signed on the IP) unless a domain + email are set.
	DOMAIN="$(grep '^RABBIT_DOMAIN=' "$RABBIT_HOME/.env" | cut -d= -f2-)"
	EMAIL="$(grep '^RABBIT_ACME_EMAIL=' "$RABBIT_HOME/.env" | cut -d= -f2-)"
	if [[ -n "$DOMAIN" && -n "$EMAIL" ]]; then
		set_env RABBIT_SITE_ADDRESS "$DOMAIN"
		set_env RABBIT_DEFAULT_SNI "$DOMAIN"
		set_env CADDY_TLS "$EMAIL"
	else
		# No domain: serve an internal (self-signed) cert for the server IP.
		# A bare ":443" has no hostname for the internal CA to issue a cert, and
		# default_sni lets clients that connect by IP (no TLS SNI) get this cert.
		SERVER_IP="$(hostname -I | awk '{print $1}')"
		set_env RABBIT_SITE_ADDRESS "$SERVER_IP"
		set_env RABBIT_DEFAULT_SNI "$SERVER_IP"
		set_env CADDY_TLS "internal"
	fi

	CREDS_PRINTED=1
	export ADMIN_PASS BASIC_PASS BASIC_USER_PRINT="rabbit"
else
	log ".env already exists — leaving it untouched."
fi

chmod 600 "$RABBIT_HOME/.env"
chown "$RABBIT_USER:$RABBIT_USER" "$RABBIT_HOME/.env"

# ── 7. ownership for scraper (Scrapyd runs as rabbit) ────────────────────────
mkdir -p "$RABBIT_HOME/scraper/.scrapyd" "$RABBIT_HOME/backups"
chown -R "$RABBIT_USER:$RABBIT_USER" "$RABBIT_HOME/scraper" "$RABBIT_HOME/backups"

# ── 8. build & start docker stack ────────────────────────────────────────────
log "Building and starting Docker stack..."
cd "$RABBIT_HOME"
docker compose build
docker compose up -d
# backend entrypoint runs migrations + seed automatically

# ── 9. systemd: Scrapyd + backup timer ───────────────────────────────────────
log "Installing systemd units..."
cp "$RABBIT_HOME/systemd/rabbit-scrapyd.service" /etc/systemd/system/
cp "$RABBIT_HOME/systemd/rabbit-backup.service" /etc/systemd/system/
cp "$RABBIT_HOME/systemd/rabbit-backup.timer" /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now rabbit-scrapyd.service
systemctl enable --now rabbit-backup.timer

# ── 10. deploy spider to Scrapyd ─────────────────────────────────────────────
log "Deploying spider to Scrapyd..."
sudo -u "$RABBIT_USER" env RABBIT_HOME="$RABBIT_HOME" bash "$RABBIT_HOME/scripts/deploy_spider.sh" || \
	warn "Spider deploy failed — run 'make deploy-spider' after checking Scrapyd."

# ── 11. logrotate ────────────────────────────────────────────────────────────
cp "$RABBIT_HOME/scripts/logrotate-rabbit" /etc/logrotate.d/rabbit

# ── 12. firewall: only 22/80/443 ─────────────────────────────────────────────
log "Configuring UFW (allow 22, 80, 443; deny the rest)..."
ufw --force reset >/dev/null
ufw default deny incoming >/dev/null
ufw default allow outgoing >/dev/null
ufw allow 22/tcp >/dev/null
ufw allow 80/tcp >/dev/null
ufw allow 443/tcp >/dev/null
# Allow ONLY the private docker bridge range to reach host Scrapyd (6800) and
# Postgres (5432). The public internet stays blocked by the default-deny above.
ufw allow from 172.16.0.0/12 to any port 6800 proto tcp >/dev/null
ufw allow from 172.16.0.0/12 to any port 5432 proto tcp >/dev/null
ufw --force enable >/dev/null

# ── done ─────────────────────────────────────────────────────────────────────
IP="$(hostname -I | awk '{print $1}')"
log "──────────────────────────────────────────────────────────────"
log "Rabbit is up.  Open:  https://${IP}/    (accept the self-signed cert)"
if [[ "${CREDS_PRINTED:-0}" == "1" ]]; then
	log "Caddy Basic Auth  ->  user: ${BASIC_USER_PRINT}   password: ${BASIC_PASS}"
	log "App admin login   ->  user: admin@rabbit.local     password: ${ADMIN_PASS}"
	log "(These are also in $RABBIT_HOME/.env — store them somewhere safe.)"
else
	log "Existing .env kept; credentials unchanged."
fi
log "Health: curl -k https://${IP}/api/health"
log "──────────────────────────────────────────────────────────────"
