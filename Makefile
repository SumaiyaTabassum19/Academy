.PHONY: help up down restart build rebuild logs logs-api logs-frontend logs-web ps \
        shell-api shell-frontend shell-web psql redis-cli \
        migrate-up migrate-down migrate-generate seed reseed test clean

COMPOSE = docker compose -f docker-compose.dev.yml
MSG ?= "empty migration message"

help: ## Show this help menu
	@echo "MTNS Academy — dev stack"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ==========================================
# LIFECYCLE
# ==========================================

up: ## Start the whole dev stack (api :8000, frontend :5173, web :3000)
	$(COMPOSE) up --build -d
	@echo ""
	@echo "  API       http://localhost:8000/docs"
	@echo "  Frontend  http://localhost:5173"
	@echo "  Web       http://localhost:3000"

down: ## Stop the stack (keeps volumes)
	$(COMPOSE) down

restart: ## Restart every service
	$(COMPOSE) restart

build: ## Build images without starting
	$(COMPOSE) build

rebuild: ## Rebuild from scratch, no cache
	$(COMPOSE) build --no-cache

ps: ## Show service status
	$(COMPOSE) ps

# ==========================================
# LOGS
# ==========================================

logs: ## Tail all logs
	$(COMPOSE) logs -f

logs-api: ## Tail backend logs
	$(COMPOSE) logs -f api

logs-frontend: ## Tail React frontend logs
	$(COMPOSE) logs -f frontend

logs-web: ## Tail Next.js web logs
	$(COMPOSE) logs -f web

# ==========================================
# SHELLS
# ==========================================

shell-api: ## Shell into the backend container
	$(COMPOSE) exec api bash

shell-frontend: ## Shell into the frontend container
	$(COMPOSE) exec frontend sh

shell-web: ## Shell into the web container
	$(COMPOSE) exec web sh

psql: ## Open psql on the dev database
	$(COMPOSE) exec postgres psql -U $${POSTGRES_USER:-mtns_user} -d $${POSTGRES_DB:-mtns_academy_db}

redis-cli: ## Open redis-cli on the dev cache
	$(COMPOSE) exec redis redis-cli

# ==========================================
# MIGRATIONS
# ==========================================

migrate-up: ## Apply all pending migrations
	$(COMPOSE) exec api alembic upgrade head

migrate-down: ## Roll back the last migration
	$(COMPOSE) exec api alembic downgrade -1

migrate-generate: ## Generate a migration (usage: make migrate-generate MSG="create users table")
	$(COMPOSE) exec api alembic revision --autogenerate -m $(MSG)

# ==========================================
# SEED DATA
# ==========================================

seed: ## Add demo data for every module (idempotent, safe to re-run)
	$(COMPOSE) exec api python -m scripts.seed_dev

reseed: ## Wipe seeded rows and demo accounts, then seed again
	$(COMPOSE) exec api python -m scripts.seed_dev --reset

# ==========================================
# QUALITY
# ==========================================

test: ## Run backend tests inside the api container
	$(COMPOSE) exec api pytest $(ARGS)

# ==========================================
# UTILITIES
# ==========================================

clean: ## Stop the stack and delete its volumes (destroys dev data)
	$(COMPOSE) down -v
