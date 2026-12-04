.PHONY: dev migrate test

dev:
	ENV=dev .venv/bin/uvicorn src.main:app --reload --port 8002

migrate:
	PYTHONPATH=. .venv/bin/python src/infra/migrate.py

test:
	PYTHONPATH=. .venv/bin/pytest -q
