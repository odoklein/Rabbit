# Rabbit — operator convenience targets.
.DEFAULT_GOAL := help
COMPOSE := docker compose

.PHONY: help deploy up down restart build ps logs migrate makemigration \
        seed deploy-spider backup restore shell-backend psql fmt test audit

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

deploy: ## Full provision of this host (run as root, first time)
	sudo bash deploy.sh

up: ## Start the stack
	$(COMPOSE) up -d

down: ## Stop the stack
	$(COMPOSE) down

restart: ## Restart the stack
	$(COMPOSE) restart

build: ## Rebuild images
	$(COMPOSE) build

ps: ## Show container status
	$(COMPOSE) ps

logs: ## Tail all logs (S=service to filter, e.g. make logs S=backend)
	$(COMPOSE) logs -f $(S)

migrate: ## Apply Alembic migrations
	$(COMPOSE) exec backend alembic upgrade head

makemigration: ## Autogenerate a migration (M="message")
	$(COMPOSE) exec backend alembic revision --autogenerate -m "$(M)"

seed: ## Re-run data seed (idempotent)
	$(COMPOSE) exec backend python -m app.seed

deploy-spider: ## Deploy the Scrapy spider to host Scrapyd
	bash scripts/deploy_spider.sh

backup: ## Run a database backup now
	sudo bash scripts/backup.sh

restore: ## Restore from a backup file (F=/path/to/dump.sql.gz)
	sudo bash scripts/restore.sh $(F)

shell-backend: ## Open a shell in the backend container
	$(COMPOSE) exec backend bash

psql: ## Open psql on the database
	$(COMPOSE) exec postgres psql -U $${POSTGRES_USER:-rabbit} -d $${POSTGRES_DB:-rabbit}

test: ## Run backend tests
	$(COMPOSE) exec backend pytest -q

audit: ## Show listening ports (verify only 80/443 are public)
	sudo ss -tlnp
