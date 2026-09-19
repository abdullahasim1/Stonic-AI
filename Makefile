.PHONY: help install dev test lint docker clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies
	pip install -r requirements.txt
	PUPPETEER_SKIP_DOWNLOAD=true npm install

dev: ## Run development server
	source venv/bin/activate && python server.py

test: ## Run tests
	python -m pytest tests/ -v

lint: ## Run linter
	pip install ruff
	ruff check . --select=E,F --ignore=E501

docker-build: ## Build Docker image
	docker build -t jarvis-ai .

docker-run: ## Run Docker container
	docker-compose up -d

docker-stop: ## Stop Docker container
	docker-compose down

clean: ## Clean cache files
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache dist build

format: ## Format code
	pip install black
	black . --line-length 120
