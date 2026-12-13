.PHONY: build run install ruff-cs-check ruff-cs-fix ruff-linter-check ruff-linter-fix check

# Сборка Docker-образа.
build:
	docker build -t unn-2026-sklyarov-bot-test .

# Локальный запуск без Docker. Переменные окружения читаются из .env.
run:
	uv run --env-file .env python -m bot

# Все проверки без автофиксов: ruff-cs-check, ruff-linter-check.
check: ruff-cs-check ruff-linter-check

# Dev-зависимости (ruff) в .venv через uv; падает, если uv.lock устарел.
install:
	uv sync --locked --group dev

# Код стайл: проверка / автоисправление (ruff format).
ruff-cs-check:
	uv run ruff format --check .

ruff-cs-fix:
	uv run ruff format .

# Линтер: проверка / автоисправление (ruff check).
ruff-linter-check:
	uv run ruff check .

ruff-linter-fix:
	uv run ruff check --fix .
