IMAGE := olegsklyarov/unn-sklyarov-bot
TAG ?= echo-aiogram

.PHONY: build build-amd64 push run install ruff-cs-check ruff-cs-fix ruff-linter-check ruff-linter-fix check

# Сборка Docker-образа под текущую машину (локальный запуск и тесты). Другой тег: make build TAG=v1
build:
	docker build -t $(IMAGE):$(TAG) .

# Сборка Docker-образа под linux/amd64 для публикации в Docker Hub.
build-amd64:
	docker buildx build --platform linux/amd64 --provenance=false -t $(IMAGE):$(TAG) --load .

# Сборка amd64-образа и публикация в Docker Hub.
push: build-amd64
	docker push $(IMAGE):$(TAG)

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
