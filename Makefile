.PHONY: install dev backend frontend viewer dev-viewer test seed clean lint fmt

PY ?= python3
PIP ?= $(PY) -m pip

install:
	$(PIP) install -e ".[dev]"

seed:
	$(PY) -m backend.app.storage.seed

backend:
	$(PY) -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	$(PY) -m streamlit run frontend/streamlit_app.py --server.port 8501

viewer:
	cd viewer && npm run dev

dev:
	@echo "Starting backend (8000) and frontend (8501) ..."
	@($(PY) -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 & \
	  $(PY) -m streamlit run frontend/streamlit_app.py --server.port 8501 & \
	  wait)

dev-viewer:
	@echo "Starting backend (8000) + HWP viewer (5173) ..."
	@($(PY) -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000 & \
	  cd viewer && npm run dev & \
	  wait)

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check backend frontend

fmt:
	$(PY) -m ruff format backend frontend

clean:
	rm -rf .pytest_cache .coverage htmlcov *.db *.db-journal
	find . -type d -name __pycache__ -exec rm -rf {} +
