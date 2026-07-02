# Updating Rabbit

Rabbit updates are pull-and-rebuild. Your data lives in the `pgdata` Docker
volume and your secrets in `.env`; neither is touched by an update.

## Standard update

```bash
cd /opt/rabbit
git pull                       # or copy in the new files

# Rebuild + restart the containerized services
docker compose build
docker compose up -d           # entrypoint auto-applies new DB migrations

# Update the scraper venv + redeploy the spider (if scraper changed)
scraper/.venv/bin/pip install -r scraper/requirements.txt
sudo systemctl restart rabbit-scrapyd
make deploy-spider
```

Re-running `sudo bash deploy.sh` is also safe — it's idempotent and will skip
anything already installed, keep your existing `.env`, and reapply migrations.

## Database migrations

Migrations run automatically on backend start (`alembic upgrade head` in the
container entrypoint). To run one manually:

```bash
make migrate
```

To create a new migration after changing models:

```bash
make makemigration M="add xyz column"
```

## Playwright / Chromium updates

If a new scraper release bumps Playwright:

```bash
scraper/.venv/bin/python -m playwright install --with-deps chromium
sudo systemctl restart rabbit-scrapyd
```

## Rollback

```bash
git checkout <previous-tag>
docker compose build && docker compose up -d
# if a migration must be undone:
docker compose exec backend alembic downgrade -1
```

Always take a backup first: `make backup`.
