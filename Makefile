.PHONY: help up down build logs test lint migrate seed

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

up: ## Start all services
	docker compose up -d

down: ## Stop all services
	docker compose down

build: ## Build all containers
	docker compose build

logs: ## Tail logs for all services
	docker compose logs -f

logs-backend: ## Tail backend logs
	docker compose logs -f backend

logs-frontend: ## Tail frontend logs
	docker compose logs -f frontend

test: ## Run backend tests
	docker compose exec backend pytest tests/ -v

test-local: ## Run backend tests locally
	cd backend && python -m pytest tests/ -v

lint: ## Run linters
	cd backend && python -m ruff check src/ tests/
	cd frontend && npx eslint src/

migrate: ## Run database migrations
	docker compose exec backend python -m src.db.migrations

seed: ## Seed database with sample data
	docker compose exec backend python -m src.db.seed

install-backend: ## Install backend dependencies locally
	cd backend && pip install -r requirements.txt

install-frontend: ## Install frontend dependencies locally
	cd frontend && npm install

dev-backend: ## Run backend in dev mode locally
	cd backend && uvicorn src.api.main:app --reload --port 8000

dev-frontend: ## Run frontend in dev mode locally
	cd frontend && npm run dev

install-sdk: ## Install the SDK in dev mode
	cd sdk && pip install -e .

clean: ## Remove all containers, volumes, and build artifacts
	docker compose down -v --rmi local
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -rf frontend/.next frontend/node_modules backend/.pytest_cache
