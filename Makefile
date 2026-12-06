.DEFAULT_GOAL := help

COMPOSE ?= docker compose
PROJECT_NAME ?= autofixies
PROD_ENV ?= .env.production
PROD_COMPOSE := $(COMPOSE) --env-file $(PROD_ENV) --project-name $(PROJECT_NAME) -f compose.production.yaml

.PHONY: help up down ps logs logs-all test prod-up prod-down prod-ps prod-logs

help:
	@echo "Available targets:"
	@echo "  make up         Build and start local app + Mailpit"
	@echo "  make down       Stop local services (keep data)"
	@echo "  make ps         Show local service status"
	@echo "  make logs       Follow app logs"
	@echo "  make logs-all   Follow logs from all local services"
	@echo "  make test       Run unit tests (requires Python dependencies)"
	@echo "  make prod-up    Build and start production services"
	@echo "  make prod-down  Stop production services (keep database)"
	@echo "  make prod-ps    Show production service status"
	@echo "  make prod-logs  Follow production app logs"

up:
	$(COMPOSE) up --build -d

down:
	$(COMPOSE) down

ps:
	$(COMPOSE) ps

logs:
	$(COMPOSE) logs -f app

logs-all:
	$(COMPOSE) logs -f

test:
	python -m unittest discover -s tests -v

prod-up:
	$(PROD_COMPOSE) up --build -d

prod-down:
	$(PROD_COMPOSE) down

prod-ps:
	$(PROD_COMPOSE) ps

prod-logs:
	$(PROD_COMPOSE) logs -f app
