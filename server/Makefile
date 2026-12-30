.DEFAULT_GOAL := help
APP := reflens.main:create_app

.PHONY: help install dev test lint format typecheck check
.PHONY: migrate revision test-db test-db-stop
.PHONY: up down logs prod-up
.PHONY: db psql

help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies, including dev tools
	uv sync

dev: ## Run the API with auto-reload on http://localhost:8000
	uv run uvicorn --factory $(APP) --reload --no-access-log

test: ## Run the tests (database tests skip unless TEST_DATABASE_URL is set)
	uv run pytest

lint: ## Check lint rules and formatting
	uv run ruff check .
	uv run ruff format --check .

format: ## Fix lint issues and format the code
	uv run ruff check --fix .
	uv run ruff format .

typecheck: ## Type-check with pyright
	uv run pyright

check: lint typecheck test ## Lint, type-check and test

migrate: ## Apply database migrations
	uv run alembic upgrade head

revision: ## Create a migration from model changes: make revision msg="add widgets"
	@test -n "$(msg)" || (echo 'usage: make revision msg="describe the change"' && exit 1)
	uv run alembic revision --autogenerate -m "$(msg)"

TEST_DB_PORT ?= 5433
TEST_DB_CONTAINER := reflens-test-db

test-db: ## Start a throwaway Postgres (with pgvector) for the database tests
	@docker rm -f $(TEST_DB_CONTAINER) >/dev/null 2>&1 || true
	@docker run -d --rm --name $(TEST_DB_CONTAINER) -e POSTGRES_PASSWORD=postgres \
	    -e POSTGRES_DB=test -p $(TEST_DB_PORT):5432 pgvector/pgvector:pg17 >/dev/null
	@# -h 127.0.0.1: during first start the image runs a socket-only server that would
	@# look "ready" before the real one is up.
	@until docker exec $(TEST_DB_CONTAINER) pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; do sleep 0.5; done
	@echo "Test database ready. Run:"
	@echo "  export TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:$(TEST_DB_PORT)/test"

test-db-stop: ## Remove the test database container
	@docker rm -f $(TEST_DB_CONTAINER) >/dev/null 2>&1 || true

up: ## Start the development stack (docker-compose.yml)
	docker compose up --build -d

db: ## Start only the development database (for `make dev` on the host)
	docker compose up -d --wait db

psql: ## Open a psql shell in the development database
	docker compose exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

down: ## Stop the development stack
	docker compose down

logs: ## Follow the development stack's logs (one service: make logs s=api)
	docker compose logs -f $(s)

prod-up: ## Start the production stack (docker-compose.prod.yml)
	docker compose -f docker-compose.prod.yml up --build -d
