.DEFAULT_GOAL := help

SERVER := $(MAKE) --no-print-directory -C server
CLIENT := cd client &&

.PHONY: help install dev server client db migrate up down logs psql
.PHONY: test lint check build preview

help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

# --- Setup ---

install: ## Install server and client dependencies
	$(SERVER) install
	$(CLIENT) npm install

# --- Run ---

dev: ## Run server and client together (Ctrl-C stops both)
	@$(MAKE) --no-print-directory -j2 server client

server: ## Run the API with auto-reload on http://localhost:8000
	$(SERVER) dev

client: ## Run the web app with hot reload on http://localhost:3000
	$(CLIENT) npm run dev

# --- Database / Docker (server/docker-compose.yml) ---

db: ## Start the development database only
	$(SERVER) db

migrate: ## Apply database migrations
	$(SERVER) migrate

up: ## Start the server's Docker stack (db, migrate, api)
	$(SERVER) up

down: ## Stop the server's Docker stack
	$(SERVER) down

logs: ## Follow the Docker stack's logs (one service: make logs s=api)
	$(SERVER) logs s=$(s)

psql: ## Open a psql shell in the development database
	$(SERVER) psql

# --- Quality ---

test: ## Run the server tests
	$(SERVER) test

lint: ## Lint server (ruff) and client (eslint)
	$(SERVER) lint
	$(CLIENT) npx eslint .

check: lint ## Lint, type-check and test
	$(SERVER) typecheck
	$(SERVER) test

# --- Client build ---

build: ## Build the client for production
	$(CLIENT) npm run build

preview: ## Preview the production client build
	$(CLIENT) npm run preview
