.PHONY: install backend frontend dev build test lint fmt auth auth-status clean

install:
	pip install -e ".[dev]"
	cd frontend && npm install

auth:
	npx -y opencode-openai-codex-auth@latest || true
	opencode auth login

auth-status:
	opencode auth list || echo "opencode not installed (mock mode will be used)"

backend:
	uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000

frontend:
	cd frontend && npm run dev

dev:
	@echo "Run 'make backend' and 'make frontend' in two terminals."

build:
	cd frontend && npm run build

test:
	pytest

lint:
	ruff check backend

fmt:
	ruff format backend

clean:
	rm -f hermes.db
	rm -rf .pytest_cache frontend/dist
