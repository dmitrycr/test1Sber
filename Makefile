.PHONY: up down reset test lint format migrate

up:
	docker compose up --build

down:
	docker compose down

reset:
	docker compose down -v

test:
	uv run pytest --cov=app --cov-report=term-missing

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check . --fix
	uv run ruff format .

migrate:
	uv run alembic upgrade head
