# DipBot Development Makefile
# Provides convenient commands for development workflow

.PHONY: help
help: ## Show this help message
	@echo "DipBot Development Commands"
	@echo "============================"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Environment setup
.PHONY: dev-setup
dev-setup: ## First time setup - install dependencies and initialize
	@echo "🚀 Starting DipBot development setup..."
	@echo "Creating .env file from template..."
	@cp -n .env.example .env || true
	@echo "Creating required directories..."
	@mkdir -p logs/backend logs/frontend scripts/init-db
	@echo "Building Docker images..."
	@docker-compose build --no-cache
	@echo "Starting services..."
	@docker-compose up -d postgres redis
	@echo "Waiting for database..."
	@sleep 5
	@echo "Running database migrations..."
	@docker-compose run --rm backend alembic upgrade head
	@echo "✅ Setup complete! Run 'make dev' to start all services"

.PHONY: dev
dev: ## Start all development services with hot reload
	@echo "🚀 Starting DipBot in development mode..."
	@docker-compose up -d
	@echo "✅ Services started!"
	@echo "📱 Frontend: http://localhost:3000"
	@echo "🔧 Backend API: http://localhost:8000"
	@echo "📊 API Docs: http://localhost:8000/docs"
	@echo "🗄️ pgAdmin: http://localhost:5050"
	@echo "📮 Redis Commander: http://localhost:8081"
	@echo "Use 'make logs' to view logs or 'make stop' to stop services"

.PHONY: dev-tools
dev-tools: ## Start development tools (pgAdmin, Redis Commander, etc.)
	@echo "🔧 Starting development tools..."
	@docker-compose --profile tools up -d
	@echo "✅ Tools started!"
	@echo "🗄️ pgAdmin: http://localhost:5050 (admin@dipbot.io / admin123)"
	@echo "📮 Redis Commander: http://localhost:8081 (admin / admin123)"
	@echo "📧 MailHog: http://localhost:8025"

.PHONY: stop
stop: ## Stop all services
	@echo "⏹️ Stopping all services..."
	@docker-compose stop
	@echo "✅ Services stopped"

.PHONY: down
down: ## Stop and remove all containers
	@echo "⏹️ Stopping and removing containers..."
	@docker-compose down
	@echo "✅ Containers removed"

.PHONY: restart
restart: ## Restart all services
	@echo "🔄 Restarting all services..."
	@docker-compose restart
	@echo "✅ Services restarted"

# Logging commands
.PHONY: logs
logs: ## View logs for all services
	@docker-compose logs -f --tail=100

.PHONY: logs-backend
logs-backend: ## View backend logs
	@docker-compose logs -f --tail=100 backend

.PHONY: logs-frontend
logs-frontend: ## View frontend logs
	@docker-compose logs -f --tail=100 frontend

.PHONY: logs-db
logs-db: ## View database logs
	@docker-compose logs -f --tail=100 postgres

.PHONY: logs-redis
logs-redis: ## View Redis logs
	@docker-compose logs -f --tail=100 redis

# Shell access
.PHONY: shell-backend
shell-backend: ## Enter backend container shell
	@docker-compose exec backend /bin/bash

.PHONY: shell-frontend
shell-frontend: ## Enter frontend container shell
	@docker-compose exec frontend /bin/sh

.PHONY: shell-db
shell-db: ## Enter PostgreSQL shell
	@docker-compose exec postgres psql -U dipbot_user -d dipbot

.PHONY: shell-redis
shell-redis: ## Enter Redis CLI
	@docker-compose exec redis redis-cli -a dipbot_redis_pass

# Database commands
.PHONY: db-migrate
db-migrate: ## Run database migrations
	@echo "🗄️ Running database migrations..."
	@docker-compose exec backend alembic upgrade head
	@echo "✅ Migrations complete"

.PHONY: db-rollback
db-rollback: ## Rollback last migration
	@echo "⏪ Rolling back last migration..."
	@docker-compose exec backend alembic downgrade -1
	@echo "✅ Rollback complete"

.PHONY: db-reset
db-reset: ## Reset database (WARNING: destroys all data)
	@echo "⚠️ WARNING: This will destroy all data!"
	@read -p "Are you sure? (y/N): " confirm && [ "$$confirm" = "y" ] || exit 1
	@echo "🗄️ Resetting database..."
	@docker-compose exec backend alembic downgrade base
	@docker-compose exec backend alembic upgrade head
	@docker-compose exec postgres psql -U dipbot_user -d dipbot -f /docker-entrypoint-initdb.d/02-seed-data.sql
	@echo "✅ Database reset complete"

.PHONY: db-seed
db-seed: ## Seed database with test data
	@echo "🌱 Seeding database..."
	@docker-compose exec postgres psql -U dipbot_user -d dipbot -f /docker-entrypoint-initdb.d/02-seed-data.sql
	@echo "✅ Database seeded"

.PHONY: db-backup
db-backup: ## Backup database
	@echo "💾 Backing up database..."
	@mkdir -p backups
	@docker-compose exec postgres pg_dump -U dipbot_user dipbot | gzip > backups/dipbot_$$(date +%Y%m%d_%H%M%S).sql.gz
	@echo "✅ Database backed up to backups/"

.PHONY: db-restore
db-restore: ## Restore database from backup (requires BACKUP_FILE)
	@if [ -z "$(BACKUP_FILE)" ]; then echo "❌ Please specify BACKUP_FILE=<path>"; exit 1; fi
	@echo "📥 Restoring database from $(BACKUP_FILE)..."
	@gunzip -c $(BACKUP_FILE) | docker-compose exec -T postgres psql -U dipbot_user dipbot
	@echo "✅ Database restored"

# Testing commands
.PHONY: test
test: ## Run all tests
	@echo "🧪 Running all tests..."
	@make test-backend
	@make test-frontend
	@make test-integration
	@echo "✅ All tests passed"

.PHONY: test-backend
test-backend: ## Run backend tests
	@echo "🧪 Running backend tests..."
	@docker-compose exec backend pytest -v

.PHONY: test-frontend
test-frontend: ## Run frontend tests
	@echo "🧪 Running frontend tests..."
	@docker-compose exec frontend npm test -- --watchAll=false

.PHONY: test-integration
test-integration: ## Run integration tests
	@echo "🧪 Running integration tests..."
	@docker-compose exec backend pytest tests/test_integration.py -v

.PHONY: test-watch
test-watch: ## Run tests in watch mode
	@echo "👀 Running tests in watch mode..."
	@docker-compose exec backend pytest-watch

# Code quality
.PHONY: lint
lint: ## Run linters
	@echo "🔍 Running linters..."
	@make lint-backend
	@make lint-frontend
	@echo "✅ Linting complete"

.PHONY: lint-backend
lint-backend: ## Run backend linters
	@echo "🔍 Linting backend..."
	@docker-compose exec backend black --check app/
	@docker-compose exec backend isort --check-only app/
	@docker-compose exec backend flake8 app/
	@docker-compose exec backend mypy app/

.PHONY: format
format: ## Format code
	@echo "✨ Formatting code..."
	@make format-backend
	@make format-frontend
	@echo "✅ Formatting complete"

.PHONY: format-backend
format-backend: ## Format backend code
	@echo "✨ Formatting backend..."
	@docker-compose exec backend black app/
	@docker-compose exec backend isort app/

.PHONY: lint-frontend
lint-frontend: ## Run frontend linters
	@echo "🔍 Linting frontend..."
	@docker-compose exec frontend npm run lint

.PHONY: format-frontend
format-frontend: ## Format frontend code
	@echo "✨ Formatting frontend..."
	@docker-compose exec frontend npm run format

# Build commands
.PHONY: build
build: ## Build all Docker images
	@echo "🔨 Building Docker images..."
	@docker-compose build
	@echo "✅ Build complete"

.PHONY: build-backend
build-backend: ## Build backend image
	@echo "🔨 Building backend image..."
	@docker-compose build backend
	@echo "✅ Backend build complete"

.PHONY: build-frontend
build-frontend: ## Build frontend image
	@echo "🔨 Building frontend image..."
	@docker-compose build frontend
	@echo "✅ Frontend build complete"

.PHONY: rebuild
rebuild: ## Rebuild all images without cache
	@echo "🔨 Rebuilding all images..."
	@docker-compose build --no-cache
	@echo "✅ Rebuild complete"

# Monitoring
.PHONY: monitor
monitor: ## Start monitoring stack (Prometheus + Grafana)
	@echo "📊 Starting monitoring stack..."
	@docker-compose --profile monitoring up -d
	@echo "✅ Monitoring started!"
	@echo "📊 Prometheus: http://localhost:9090"
	@echo "📈 Grafana: http://localhost:3001 (admin / admin123)"

.PHONY: stats
stats: ## Show container statistics
	@docker stats --no-stream

.PHONY: ps
ps: ## Show running containers
	@docker-compose ps

# Debugging
.PHONY: debug-backend
debug-backend: ## Start backend with debugger attached
	@echo "🐛 Starting backend in debug mode..."
	@echo "Attach debugger to localhost:5678"
	@docker-compose exec backend python -m debugpy --listen 0.0.0.0:5678 --wait-for-client -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

.PHONY: debug-frontend
debug-frontend: ## Start frontend with debugging enabled
	@echo "🐛 Starting frontend in debug mode..."
	@echo "Open Chrome DevTools or React DevTools"
	@docker-compose exec frontend npm run start:debug

# Cleanup
.PHONY: clean
clean: ## Remove all containers, volumes, and images
	@echo "⚠️ WARNING: This will remove all containers, volumes, and images!"
	@read -p "Are you sure? (y/N): " confirm && [ "$$confirm" = "y" ] || exit 1
	@echo "🧹 Cleaning up..."
	@docker-compose down -v --rmi all
	@docker system prune -af
	@rm -rf logs/*
	@echo "✅ Cleanup complete"

.PHONY: clean-volumes
clean-volumes: ## Remove all volumes
	@echo "⚠️ WARNING: This will remove all volumes and data!"
	@read -p "Are you sure? (y/N): " confirm && [ "$$confirm" = "y" ] || exit 1
	@echo "🧹 Removing volumes..."
	@docker-compose down -v
	@echo "✅ Volumes removed"

.PHONY: clean-logs
clean-logs: ## Clear all log files
	@echo "🧹 Clearing logs..."
	@rm -rf logs/backend/* logs/frontend/*
	@echo "✅ Logs cleared"

# Utilities
.PHONY: api-docs
api-docs: ## Open API documentation
	@echo "📚 Opening API documentation..."
	@open http://localhost:8000/docs || xdg-open http://localhost:8000/docs || echo "Visit http://localhost:8000/docs"

.PHONY: generate-types
generate-types: ## Generate TypeScript types from OpenAPI
	@echo "📝 Generating TypeScript types..."
	@docker-compose exec backend node scripts/generate-types.js
	@echo "✅ Types generated"

.PHONY: update-deps
update-deps: ## Update all dependencies
	@echo "📦 Updating dependencies..."
	@docker-compose exec backend poetry update
	@docker-compose exec frontend npm update
	@echo "✅ Dependencies updated"

.PHONY: check-security
check-security: ## Check for security vulnerabilities
	@echo "🔒 Checking for security vulnerabilities..."
	@docker-compose exec backend safety check
	@docker-compose exec frontend npm audit
	@echo "✅ Security check complete"

# Docker compose shortcuts
.PHONY: up
up: dev ## Alias for 'make dev'

.PHONY: start
start: dev ## Alias for 'make dev'

.PHONY: status
status: ps ## Alias for 'make ps'

# Production
.PHONY: prod-build
prod-build: ## Build production images
	@echo "🏭 Building production images..."
	@docker build -f backend/Dockerfile -t dipbot-backend:latest backend/
	@docker build -f frontend/Dockerfile -t dipbot-frontend:latest frontend/
	@echo "✅ Production build complete"

.PHONY: prod-deploy
prod-deploy: ## Deploy to production (requires configuration)
	@echo "🚀 Deploying to production..."
	@echo "Not implemented - configure your deployment strategy"

# Default target
.DEFAULT_GOAL := help