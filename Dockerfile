FROM python:3.14-alpine AS build

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.14-alpine

WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY bot/ bot/
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app
CMD ["python", "-u", "-m", "bot"]
