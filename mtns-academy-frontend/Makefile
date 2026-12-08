.PHONY: help install dev build preview lint typecheck up up-prod down logs clean

# ==========================================
# MAIN COMMANDS
# ==========================================

help: ## Show this help menu
	@echo "MTNS Academy Frontend Commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies
	npm install

dev: ## Run the Vite dev server locally
	npm run dev

build: ## Type-check and build for production
	npm run build

preview: ## Preview the production build locally
	npm run preview

# ==========================================
# QUALITY
# ==========================================

lint: ## Run eslint
	npm run lint

typecheck: ## Run tsc with no output (type-check only)
	npx tsc --noEmit

# ==========================================
# DOCKER
# ==========================================

up: ## Start the dev server in Docker (hot reload, http://localhost:5173)
	docker compose up --build frontend-dev

up-prod: ## Build and run the production image via nginx (http://localhost:3000)
	docker compose up --build -d frontend

down: ## Stop all docker compose services
	docker compose down

logs: ## Tail the dev container logs (Ctrl+C to exit)
	docker compose logs -f frontend-dev

# ==========================================
# UTILITIES
# ==========================================

clean: ## Remove node_modules, dist, and the TanStack Router cache
	rm -rf node_modules dist .tanstack
