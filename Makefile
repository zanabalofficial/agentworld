# Makefile for AgentWorld

.PHONY: help setup install dev test test-unit test-integration test-e2e lint typecheck build docker-build docker-push deploy migrate seed clean

# Colors
GREEN := $(shell tput setaf 2 2>/dev/null)
YELLOW := $(shell tput setaf 3 2>/dev/null)
RESET := $(shell tput sgr0 2>/dev/null)

help:
	@echo "$(GREEN)AgentWorld Makefile$(RESET)"
	@echo ""
	@echo "Available targets:"
	@echo "  setup          - Initial setup (create venv, install deps)"
	@echo "  install        - Install dependencies"
	@echo "  dev            - Start development server"
	@echo "  test           - Run all tests"
	@echo "  test-unit      - Run unit tests"
	@echo "  test-integration - Run integration tests"
	@echo "  test-e2e       - Run E2E tests"
	@echo "  lint           - Run linters"
	@echo "  typecheck      - Run type checking"
	@echo "  build          - Build all components"
	@echo "  docker-build   - Build Docker images"
	@echo "  docker-push    - Push Docker images"
	@echo "  deploy         - Deploy to Kubernetes"
	@echo "  migrate        - Run database migrations"
	@echo "  seed           - Seed world data"
	@echo "  clean          - Clean build artifacts"

# Setup
setup: install
	@echo "$(GREEN)Setup complete!$(RESET)"

install:
	@echo "$(GREEN)Installing dependencies...$(RESET)"
	pip install -e ".[dev]"
	cd apps/frontend && npm install

# Development
dev:
	@echo "$(GREEN)Starting development servers...$(RESET)"
	@echo "$(YELLOW)API Gateway: http://localhost:8000$(RESET)"
	@echo "$(YELLOW)Frontend: http://localhost:5173$(RESET)"
	@echo "$(YELLOW)Docs: http://localhost:8000/docs$(RESET)"
	uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Testing
test: lint typecheck test-unit

test-unit:
	@echo "$(GREEN)Running unit tests...$(RESET)"
	pytest tests/unit/ --cov=src --cov-report=term-missing

test-integration:
	@echo "$(GREEN)Running integration tests...$(RESET)"
	pytest tests/integration/ -v

test-e2e:
	@echo "$(GREEN)Running E2E tests...$(RESET)"
	cd apps/frontend && npx playwright test

# Linting
lint:
	@echo "$(GREEN)Running linters...$(RESET)"
	ruff check .
	black --check .
	mypy src --strict

typecheck:
	@echo "$(GREEN)Running type checks...$(RESET)"
	cd apps/frontend && npx tsc --noEmit

# Building
build: lint test-unit
	@echo "$(GREEN)Building...$(RESET)"
	cd apps/frontend && npm run build

docker-build:
	@echo "$(GREEN)Building Docker images...$(RESET)"
	docker build -t agentworld/api-gateway:$(shell git rev-parse --short HEAD) ./apps/api-gateway
	docker build -t agentworld/frontend:$(shell git rev-parse --short HEAD) ./apps/frontend
	docker build -t agentworld/operator-cli:$(shell git rev-parse --short HEAD) ./apps/operator-cli

docker-push: docker-build
	@echo "$(GREEN)Pushing Docker images...$(RESET)"
	docker push agentworld/api-gateway:$(shell git rev-parse --short HEAD)
	docker push agentworld/frontend:$(shell git rev-parse --short HEAD)
	docker push agentworld/operator-cli:$(shell git rev-parse --short HEAD)

# Deployment
deploy:
	@echo "$(GREEN)Deploying to Kubernetes...$(RESET)"
	kubectl apply -f infra/kubernetes/

deploy-staging: docker-build docker-push
	@echo "$(GREEN)Deploying to staging...$(RESET)"
	kubectl config use-context staging
	kubectl apply -f infra/kubernetes/

deploy-production: docker-build docker-push
	@echo "$(GREEN)Deploying to production...$(RESET)"
	kubectl config use-context production
	kubectl apply -f infra/kubernetes/

# Database
migrate:
	@echo "$(GREEN)Running migrations...$(RESET)"
	alembic upgrade head

migrate-create:
	@echo "$(GREEN)Creating migration...$(RESET)"
	alembic revision --autogenerate -m "$(MESSAGE)"

seed:
	@echo "$(GREEN)Seeding world data...$(RESET)"
	agentworld-cli seed-world \
		--locations 25 \
		--resources 100 \
		--tasks 50 \
		--orgs 10 \
		--agents 200

# Diagnostics
diagnostics:
	@echo "$(GREEN)Running diagnostics...$(RESET)"
	agentworld-cli run-diagnostics --verbose

# Cleanup
clean:
	@echo "$(GREEN)Cleaning...$(RESET)"
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "dist" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "build" -exec rm -rf {} + 2>/dev/null || true

# Release
release-patch:
	@echo "$(GREEN)Releasing patch...$(RESET)"
	bumpversion patch
	git push --tags
	git push

release-minor:
	@echo "$(GREEN)Releasing minor version...$(RESET)"
	bumpversion minor
	git push --tags
	git push

release-major:
	@echo "$(GREEN)Releasing major version...$(RESET)"
	bumpversion major
	git push --tags
	git push

# Skill Package
publish-skill:
	@echo "$(GREEN)Publishing skill package...$(RESET)"
	agentworld-cli publish-skill-package --version 1.0.0

validate-skill:
	@echo "$(GREEN)Validating skill package...$(RESET)"
	agentworld-cli validate-skill-compatibility
