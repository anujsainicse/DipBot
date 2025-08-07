# ============================================
# DipBot Makefile
# ============================================
# Development automation commands for DipBot
# Run 'make help' to see available commands

# Shell configuration
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

# Make configuration
.DEFAULT_GOAL := help
.DELETE_ON_ERROR:
.SUFFIXES:
.PHONY: help setup dev test clean logs

# Color output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[0;33m
BLUE := \033[0;34m
NC := \033[0m # No Color

# Project variables
PROJECT_NAME := dipbot
DOCKER_COMPOSE := docker-compose
BACKEND_DIR := backend
FRONTEND_DIR := frontend
PYTHON_VERSION := 3.11
NODE_VERSION := 18

# Docker compose files
COMPOSE_FILE := docker-compose.yml
COMPOSE_PROD_FILE := docker-compose.prod.yml

# Detect OS for platform-specific commands
UNAME_S := $(shell uname -s)
ifeq ($(UNAME_S),Linux)
    OPEN_CMD := xdg-open
endif
ifeq ($(UNAME_S),Darwin)
    OPEN_CMD := open
endif

# ============================================
# Help Command
# ============================================
help: ## Show this help message
	@echo -e "$(BLUE)DipBot Development Commands$(NC)"
	@echo -e "$(YELLOW)==============================$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-20s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo -e "$(YELLOW)Usage:$(NC) make [command]"
	@echo -e "$(YELLOW)Example:$(NC) make dev"

# ============================================
# Setup Commands
# ============================================
setup: ## Initial project setup (install dependencies, create .env, build containers)
	@echo -e "$(BLUE)🚀 Setting up DipBot...$(NC)"
	
	# Check for required tools
	@command -v docker >/dev/null 2>&1 || { echo -e "$(RED)❌ Docker is not installed$(NC)"; exit 1; }
	@command -v docker-compose >/dev/null 2>&1 || { echo -e "$(RED)❌ Docker Compose is not installed$(NC)"; exit 1; }
	
	# Create .env file if it doesn't exist
	@if [ ! -f .env ]; then \
		echo -e "$(YELLOW)📝 Creating .env file from .env.example...$(NC)"; \
		cp .env.example .env; \
		echo -e "$(GREEN)✅ .env file created. Please update with your values.$(NC)"; \
	else \
		echo -e "$(GREEN)✅ .env file already exists$(NC)"; \
	fi
	
	# Create necessary directories
	@echo -e "$(YELLOW)📁 Creating project directories...$(NC)"
	@mkdir -p $(BACKEND_DIR)/{app,tests,alembic,scripts,logs}
	@mkdir -p $(FRONTEND_DIR)/{src,public,tests}
	@mkdir -p .github/workflows
	
	# Setup Python virtual environment for local development
	@echo -e "$(YELLOW)🐍 Setting up Python environment...$(NC)"
	@if [ ! -d "$(BACKEND_DIR)/venv" ]; then \
		cd $(BACKEND_DIR) && python$(PYTHON_VERSION) -m venv venv; \
		echo -e "$(GREEN)✅ Python virtual environment created$(NC)"; \
	fi
	
	# Install Python dependencies
	@if [ -f "$(BACKEND_DIR)/requirements.txt" ]; then \
		echo -e "$(YELLOW)📦 Installing Python dependencies...$(NC)"; \
		cd $(BACKEND_DIR) && ./venv/bin/pip install -r requirements.txt; \
	fi
	
	# Install Node dependencies
	@if [ -f "$(FRONTEND_DIR)/package.json" ]; then \
		echo -e "$(YELLOW)📦 Installing Node dependencies...$(NC)"; \
		cd $(FRONTEND_DIR) && npm install; \
	fi
	
	# Build Docker images
	@echo -e "$(YELLOW)🐳 Building Docker images...$(NC)"
	@$(DOCKER_COMPOSE) build --parallel
	
	# Initialize database
	@echo -e "$(YELLOW)🗄️ Initializing database...$(NC)"
	@$(DOCKER_COMPOSE) up -d postgres redis
	@sleep 5  # Wait for services to start
	@$(DOCKER_COMPOSE) down
	
	@echo -e "$(GREEN)✅ Setup complete! Run 'make dev' to start development.$(NC)"

# ============================================
# Development Commands
# ============================================
dev: ## Start development environment (all services with hot reload)
	@echo -e "$(BLUE)🚀 Starting DipBot development environment...$(NC)"
	@$(DOCKER_COMPOSE) up -d
	@echo -e "$(GREEN)✅ Services started!$(NC)"
	@echo ""
	@echo -e "$(YELLOW)📍 Service URLs:$(NC)"
	@echo -e "  Frontend:       $(BLUE)http://localhost:5173$(NC)"
	@echo -e "  Backend API:    $(BLUE)http://localhost:8000$(NC)"
	@echo -e "  API Docs:       $(BLUE)http://localhost:8000/docs$(NC)"
	@echo -e "  Database Admin: $(BLUE)http://localhost:8080$(NC)"
	@echo -e "  Flower:         $(BLUE)http://localhost:5555$(NC)"
	@echo ""
	@echo -e "$(YELLOW)📋 Commands:$(NC)"
	@echo -e "  View logs:      $(GREEN)make logs$(NC)"
	@echo -e "  Stop services:  $(GREEN)make stop$(NC)"
	@echo -e "  Run tests:      $(GREEN)make test$(NC)"

dev-backend: ## Start only backend services (API, DB, Redis)
	@echo -e "$(BLUE)🚀 Starting backend services...$(NC)"
	@$(DOCKER_COMPOSE) up -d postgres redis backend celery-worker celery-beat
	@echo -e "$(GREEN)✅ Backend services started!$(NC)"

dev-frontend: ## Start only frontend service
	@echo -e "$(BLUE)🚀 Starting frontend service...$(NC)"
	@$(DOCKER_COMPOSE) up -d frontend
	@echo -e "$(GREEN)✅ Frontend service started!$(NC)"

dev-local: ## Run services locally without Docker (requires local setup)
	@echo -e "$(BLUE)🚀 Starting local development...$(NC)"
	@trap 'kill 0' INT; \
	(cd $(BACKEND_DIR) && ./venv/bin/uvicorn app.main:app --reload --port 8000) & \
	(cd $(FRONTEND_DIR) && npm run dev) & \
	wait

# ============================================
# Docker Commands
# ============================================
build: ## Build Docker images
	@echo -e "$(YELLOW)🐳 Building Docker images...$(NC)"
	@$(DOCKER_COMPOSE) build --parallel
	@echo -e "$(GREEN)✅ Build complete!$(NC)"

rebuild: ## Rebuild Docker images (no cache)
	@echo -e "$(YELLOW)🐳 Rebuilding Docker images (no cache)...$(NC)"
	@$(DOCKER_COMPOSE) build --no-cache --parallel
	@echo -e "$(GREEN)✅ Rebuild complete!$(NC)"

up: ## Start all services in background
	@$(DOCKER_COMPOSE) up -d

down: ## Stop all services
	@echo -e "$(YELLOW)⏹️ Stopping services...$(NC)"
	@$(DOCKER_COMPOSE) down
	@echo -e "$(GREEN)✅ Services stopped!$(NC)"

stop: ## Stop all services (alias for down)
	@$(MAKE) down

restart: ## Restart all services
	@echo -e "$(YELLOW)🔄 Restarting services...$(NC)"
	@$(DOCKER_COMPOSE) restart
	@echo -e "$(GREEN)✅ Services restarted!$(NC)"

ps: ## Show running services
	@$(DOCKER_COMPOSE) ps

# ============================================
# Database Commands
# ============================================
db-migrate: ## Run database migrations
	@echo -e "$(YELLOW)🗄️ Running database migrations...$(NC)"
	@$(DOCKER_COMPOSE) exec backend alembic upgrade head
	@echo -e "$(GREEN)✅ Migrations complete!$(NC)"

db-rollback: ## Rollback last database migration
	@echo -e "$(YELLOW)🗄️ Rolling back last migration...$(NC)"
	@$(DOCKER_COMPOSE) exec backend alembic downgrade -1
	@echo -e "$(GREEN)✅ Rollback complete!$(NC)"

db-reset: ## Reset database (drop and recreate)
	@echo -e "$(RED)⚠️ This will delete all data! Press Ctrl+C to cancel...$(NC)"
	@sleep 3
	@echo -e "$(YELLOW)🗄️ Resetting database...$(NC)"
	@$(DOCKER_COMPOSE) down -v
	@$(DOCKER_COMPOSE) up -d postgres
	@sleep 5
	@$(DOCKER_COMPOSE) exec backend alembic upgrade head
	@echo -e "$(GREEN)✅ Database reset complete!$(NC)"

db-shell: ## Open PostgreSQL shell
	@$(DOCKER_COMPOSE) exec postgres psql -U ${POSTGRES_USER:-dipbot_user} -d ${POSTGRES_DB:-dipbot}

db-backup: ## Create database backup
	@echo -e "$(YELLOW)💾 Creating database backup...$(NC)"
	@mkdir -p backups
	@$(DOCKER_COMPOSE) exec postgres pg_dump -U ${POSTGRES_USER:-dipbot_user} ${POSTGRES_DB:-dipbot} | gzip > backups/dipbot_$(shell date +%Y%m%d_%H%M%S).sql.gz
	@echo -e "$(GREEN)✅ Backup created in backups/ directory$(NC)"

# ============================================
# Testing Commands
# ============================================
test: ## Run all tests (backend and frontend)
	@echo -e "$(BLUE)🧪 Running all tests...$(NC)"
	@$(MAKE) test-backend
	@$(MAKE) test-frontend
	@echo -e "$(GREEN)✅ All tests complete!$(NC)"

test-backend: ## Run backend tests
	@echo -e "$(YELLOW)🧪 Running backend tests...$(NC)"
	@$(DOCKER_COMPOSE) exec backend pytest tests/ -v --cov=app --cov-report=term-missing

test-frontend: ## Run frontend tests
	@echo -e "$(YELLOW)🧪 Running frontend tests...$(NC)"
	@$(DOCKER_COMPOSE) exec frontend npm test

test-watch: ## Run tests in watch mode
	@echo -e "$(YELLOW)🧪 Running tests in watch mode...$(NC)"
	@$(DOCKER_COMPOSE) exec backend pytest-watch tests/ &
	@$(DOCKER_COMPOSE) exec frontend npm run test:watch

lint: ## Run linters (Python and TypeScript)
	@echo -e "$(YELLOW)🔍 Running linters...$(NC)"
	@$(MAKE) lint-backend
	@$(MAKE) lint-frontend
	@echo -e "$(GREEN)✅ Linting complete!$(NC)"

lint-backend: ## Run Python linters
	@echo -e "$(YELLOW)🔍 Linting Python code...$(NC)"
	@$(DOCKER_COMPOSE) exec backend black app/ tests/
	@$(DOCKER_COMPOSE) exec backend flake8 app/ tests/
	@$(DOCKER_COMPOSE) exec backend mypy app/

lint-frontend: ## Run TypeScript/ESLint
	@echo -e "$(YELLOW)🔍 Linting TypeScript code...$(NC)"
	@$(DOCKER_COMPOSE) exec frontend npm run lint
	@$(DOCKER_COMPOSE) exec frontend npm run format

# ============================================
# Logging Commands
# ============================================
logs: ## View logs from all services
	@$(DOCKER_COMPOSE) logs -f --tail=100

logs-backend: ## View backend logs
	@$(DOCKER_COMPOSE) logs -f --tail=100 backend

logs-frontend: ## View frontend logs
	@$(DOCKER_COMPOSE) logs -f --tail=100 frontend

logs-db: ## View database logs
	@$(DOCKER_COMPOSE) logs -f --tail=100 postgres

logs-redis: ## View Redis logs
	@$(DOCKER_COMPOSE) logs -f --tail=100 redis

logs-celery: ## View Celery logs
	@$(DOCKER_COMPOSE) logs -f --tail=100 celery-worker celery-beat

# ============================================
# Shell Access Commands
# ============================================
shell-backend: ## Open shell in backend container
	@$(DOCKER_COMPOSE) exec backend /bin/bash

shell-frontend: ## Open shell in frontend container
	@$(DOCKER_COMPOSE) exec frontend /bin/sh

shell-python: ## Open Python shell with app context
	@$(DOCKER_COMPOSE) exec backend python -i -c "from app.main import *"

# ============================================
# Cleanup Commands
# ============================================
clean: ## Clean up everything (containers, volumes, cache)
	@echo -e "$(RED)⚠️ This will delete all containers, volumes, and cache! Press Ctrl+C to cancel...$(NC)"
	@sleep 3
	@echo -e "$(YELLOW)🧹 Cleaning up...$(NC)"
	
	# Stop and remove containers
	@$(DOCKER_COMPOSE) down -v --remove-orphans
	
	# Remove Docker images
	@docker images -q $(PROJECT_NAME)* | xargs -r docker rmi -f
	
	# Clean Python cache
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	
	# Clean Node cache
	@rm -rf $(FRONTEND_DIR)/node_modules 2>/dev/null || true
	@rm -rf $(FRONTEND_DIR)/.next 2>/dev/null || true
	@rm -rf $(FRONTEND_DIR)/dist 2>/dev/null || true
	
	# Clean logs
	@rm -rf $(BACKEND_DIR)/logs/* 2>/dev/null || true
	
	@echo -e "$(GREEN)✅ Cleanup complete!$(NC)"

clean-cache: ## Clean only cache files
	@echo -e "$(YELLOW)🧹 Cleaning cache files...$(NC)"
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	@rm -rf $(FRONTEND_DIR)/.next 2>/dev/null || true
	@echo -e "$(GREEN)✅ Cache cleaned!$(NC)"

# ============================================
# Production Commands
# ============================================
prod-build: ## Build production images
	@echo -e "$(YELLOW)🏭 Building production images...$(NC)"
	@docker-compose -f $(COMPOSE_PROD_FILE) build
	@echo -e "$(GREEN)✅ Production build complete!$(NC)"

prod-deploy: ## Deploy to production (requires additional setup)
	@echo -e "$(YELLOW)🚀 Deploying to production...$(NC)"
	@echo -e "$(RED)⚠️ Production deployment requires additional configuration$(NC)"
	@echo -e "Please ensure you have:"
	@echo -e "  - Updated production environment variables"
	@echo -e "  - Configured your deployment target"
	@echo -e "  - Set up proper secrets management"

# ============================================
# Utility Commands
# ============================================
info: ## Show project information
	@echo -e "$(BLUE)📊 DipBot Project Information$(NC)"
	@echo -e "$(YELLOW)==============================$(NC)"
	@echo -e "Project: $(GREEN)$(PROJECT_NAME)$(NC)"
	@echo -e "Python: $(GREEN)$(PYTHON_VERSION)$(NC)"
	@echo -e "Node: $(GREEN)$(NODE_VERSION)$(NC)"
	@echo -e "Docker: $(GREEN)$(shell docker --version)$(NC)"
	@echo -e "Docker Compose: $(GREEN)$(shell docker-compose --version)$(NC)"

check: ## Check system requirements
	@echo -e "$(YELLOW)🔍 Checking system requirements...$(NC)"
	@command -v docker >/dev/null 2>&1 && echo -e "$(GREEN)✅ Docker installed$(NC)" || echo -e "$(RED)❌ Docker not found$(NC)"
	@command -v docker-compose >/dev/null 2>&1 && echo -e "$(GREEN)✅ Docker Compose installed$(NC)" || echo -e "$(RED)❌ Docker Compose not found$(NC)"
	@command -v python$(PYTHON_VERSION) >/dev/null 2>&1 && echo -e "$(GREEN)✅ Python $(PYTHON_VERSION) installed$(NC)" || echo -e "$(YELLOW)⚠️ Python $(PYTHON_VERSION) not found (not required for Docker)$(NC)"
	@command -v node >/dev/null 2>&1 && echo -e "$(GREEN)✅ Node.js installed$(NC)" || echo -e "$(YELLOW)⚠️ Node.js not found (not required for Docker)$(NC)"

open: ## Open application in browser
	@echo -e "$(YELLOW)🌐 Opening application...$(NC)"
	@$(OPEN_CMD) http://localhost:5173 2>/dev/null || echo -e "$(YELLOW)Please open http://localhost:5173 in your browser$(NC)"

# ============================================
# Git Commands
# ============================================
git-hooks: ## Install git hooks
	@echo -e "$(YELLOW)🪝 Installing git hooks...$(NC)"
	@cp .github/hooks/* .git/hooks/ 2>/dev/null || echo -e "$(YELLOW)No git hooks found$(NC)"
	@chmod +x .git/hooks/* 2>/dev/null || true
	@echo -e "$(GREEN)✅ Git hooks installed!$(NC)"

# Default target
.DEFAULT: help