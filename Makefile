.PHONY: dev prod test migrate

dev:
	@echo "Starting backend (ENV=dev, port 8002) + frontend (port 5176, base /pde/)..."
	@trap 'kill 0' EXIT; \
	(cd backend && ENV=dev .venv/bin/uvicorn src.main:app --reload --port 8002) & \
	(cd frontend && pnpm dev) & \
	wait

prod:
	@echo "Starting backend (ENV=prod, port 8002) + frontend (port 5176)..."
	@trap 'kill 0' EXIT; \
	(cd backend && ENV=prod .venv/bin/uvicorn src.main:app --port 8002) & \
	(cd frontend && pnpm dev) & \
	wait

migrate:
	cd backend && PYTHONPATH=. .venv/bin/python src/infra/migrate.py

test:
	cd backend && PYTHONPATH=. .venv/bin/pytest -q
