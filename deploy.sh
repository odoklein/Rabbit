#!/bin/bash
set -euo pipefail

# ──────────────────────────────────────────────
# Rabbit — Script de déploiement VPS
# Exécuter en tant que root sur Ubuntu 22.04+
# Usage: bash deploy.sh
# ──────────────────────────────────────────────

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log()  { echo -e "${GREEN}[RABBIT]${NC} $1"; }
warn() { echo -e "${YELLOW}[ATTENTION]${NC} $1"; }
err()  { echo -e "${RED}[ERREUR]${NC} $1"; exit 1; }

# ── Vérifications ──
[[ $EUID -ne 0 ]] && err "Ce script doit être exécuté en tant que root"

RABBIT_DIR="/opt/rabbit"
VENV_DIR="${RABBIT_DIR}/venv"

log "=== Déploiement de Rabbit ==="

# ── 1. Vérifier si Coolify est installé ──
if docker ps 2>/dev/null | grep -q coolify; then
    warn "Coolify détecté. Le déploiement utilisera Docker Compose en parallèle."
    warn "Assurez-vous que les ports 80/443 ne sont pas en conflit."
fi

# ── 2. Dépendances système ──
log "Installation des dépendances système..."
apt-get update -qq
apt-get install -y -qq \
    python3 python3-venv python3-pip \
    curl wget git \
    build-essential libpq-dev \
    ca-certificates gnupg lsb-release

# ── 3. Docker ──
if ! command -v docker &>/dev/null; then
    log "Installation de Docker..."
    curl -fsSL https://get.docker.com | sh
    systemctl enable --now docker
else
    log "Docker déjà installé"
fi

if ! command -v docker compose &>/dev/null; then
    if ! docker compose version &>/dev/null; then
        log "Installation de Docker Compose plugin..."
        apt-get install -y -qq docker-compose-plugin
    fi
fi

# ── 4. Utilisateur système ──
if ! id -u rabbit &>/dev/null 2>&1; then
    log "Création de l'utilisateur rabbit..."
    useradd -r -m -s /bin/bash rabbit
    usermod -aG docker rabbit
fi

# ── 5. Copier le projet ──
log "Installation du projet dans ${RABBIT_DIR}..."
if [ -d "${RABBIT_DIR}" ]; then
    warn "${RABBIT_DIR} existe déjà — sauvegarde du .env"
    [ -f "${RABBIT_DIR}/.env" ] && cp "${RABBIT_DIR}/.env" /tmp/rabbit_env_backup
fi

mkdir -p "${RABBIT_DIR}"

# Si on est dans le répertoire du projet, copier les fichiers
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "${SCRIPT_DIR}/docker-compose.yml" ]; then
    log "Copie des fichiers depuis ${SCRIPT_DIR}..."
    rsync -a --exclude='.git' --exclude='venv' --exclude='__pycache__' \
        --exclude='*.pyc' --exclude='.env' \
        "${SCRIPT_DIR}/" "${RABBIT_DIR}/"
fi

# Restaurer le .env si sauvegardé
[ -f /tmp/rabbit_env_backup ] && mv /tmp/rabbit_env_backup "${RABBIT_DIR}/.env"

# ── 6. Fichier .env ──
if [ ! -f "${RABBIT_DIR}/.env" ]; then
    log "Création du fichier .env..."
    SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
    PG_PASS=$(python3 -c "import secrets; print(secrets.token_urlsafe(16))")

    cat > "${RABBIT_DIR}/.env" << ENVEOF
# Postgres
POSTGRES_USER=rabbit
POSTGRES_PASSWORD=${PG_PASS}
POSTGRES_DB=rabbit

# Backend
DATABASE_URL=postgresql+asyncpg://rabbit:${PG_PASS}@postgres:5432/rabbit
SCRAPYD_URL=http://127.0.0.1:6800
PROXY_POOL_URL=
SECRET_KEY=${SECRET_KEY}

# Scraper (Scrapyd tourne sur l'hôte, accès Postgres via localhost)
SCRAPER_DATABASE_URL=postgresql://rabbit:${PG_PASS}@127.0.0.1:5432/rabbit

# Caddy
CADDY_BASIC_AUTH_USER=admin
CADDY_BASIC_AUTH_HASH=\$2a\$14\$changez_moi_avec_caddy_hash
DOMAIN=localhost
ENVEOF

    chmod 600 "${RABBIT_DIR}/.env"
    warn "Fichier .env créé avec des valeurs par défaut."
    warn "IMPORTANT: Modifiez PROXY_POOL_URL, DOMAIN et CADDY_BASIC_AUTH_HASH"
    warn "Pour générer le hash: docker run --rm caddy:2-alpine caddy hash-password"
fi

# ── 7. Environnement Python ──
log "Configuration de l'environnement Python..."
python3 -m venv "${VENV_DIR}"
source "${VENV_DIR}/bin/activate"

pip install --quiet --upgrade pip
pip install --quiet -r "${RABBIT_DIR}/scraper/requirements.txt"

# ── 8. Playwright ──
log "Installation de Playwright + Chromium..."
pip install --quiet playwright
playwright install --with-deps chromium

# ── 9. Service systemd Scrapyd ──
log "Configuration du service Scrapyd..."
cat > /etc/systemd/system/scrapyd-rabbit.service << SVCEOF
[Unit]
Description=Scrapyd - Rabbit Spider Orchestration
After=network.target docker.service

[Service]
Type=simple
User=root
WorkingDirectory=${RABBIT_DIR}/scraper
ExecStart=${VENV_DIR}/bin/scrapyd
Restart=always
RestartSec=5
EnvironmentFile=${RABBIT_DIR}/.env

[Install]
WantedBy=multi-user.target
SVCEOF

# Copier la config scrapyd
cp "${RABBIT_DIR}/scraper/scrapyd.conf" "${RABBIT_DIR}/scraper/scrapyd.conf" 2>/dev/null || true

systemctl daemon-reload
systemctl enable scrapyd-rabbit
systemctl restart scrapyd-rabbit

log "Attente du démarrage de Scrapyd..."
sleep 3

# Vérifier que Scrapyd est actif
if curl -s http://127.0.0.1:6800/daemonstatus.json | grep -q '"status": "ok"'; then
    log "Scrapyd est opérationnel"
else
    warn "Scrapyd ne répond pas encore. Vérifiez: journalctl -u scrapyd-rabbit"
fi

# ── 10. Déployer le spider ──
log "Déploiement du spider sur Scrapyd..."
cd "${RABBIT_DIR}/scraper"
"${VENV_DIR}/bin/scrapyd-deploy" default || warn "Échec du déploiement du spider (Scrapyd pas encore prêt ?)"

# ── 11. Docker Compose ──
log "Lancement de Docker Compose..."
cd "${RABBIT_DIR}"
docker compose up -d

# Attendre Postgres
log "Attente de la disponibilité de Postgres..."
for i in $(seq 1 30); do
    if docker compose exec -T postgres pg_isready -U rabbit -q 2>/dev/null; then
        log "Postgres est prêt"
        break
    fi
    sleep 1
done

# ── 12. Permissions ──
chown -R rabbit:rabbit "${RABBIT_DIR}" 2>/dev/null || true

# ── 13. Résumé ──
echo ""
log "=========================================="
log "  Rabbit déployé avec succès !"
log "=========================================="
echo ""
log "Services:"
log "  - Postgres:  127.0.0.1:5432"
log "  - Scrapyd:   127.0.0.1:6800 (interne uniquement)"
log "  - Backend:   127.0.0.1:8000"
log "  - Dashboard: https://\$(grep DOMAIN ${RABBIT_DIR}/.env | cut -d= -f2)"
echo ""
warn "Prochaines étapes:"
warn "  1. Modifiez ${RABBIT_DIR}/.env (DOMAIN, PROXY_POOL_URL, CADDY_BASIC_AUTH_HASH)"
warn "  2. docker run --rm caddy:2-alpine caddy hash-password  (pour le hash)"
warn "  3. docker compose restart caddy  (après modification du .env)"
warn "  4. Testez: ouvrez le dashboard et lancez une mission"
echo ""
