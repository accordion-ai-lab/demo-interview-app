# Image for the api app. Python is the runtime; uv is the package manager,
# baked into this base image.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /usr/src/api

# Keep the virtualenv outside the source tree: docker-compose bind-mounts
# ./api over /usr/src/api for hot reload, which would otherwise mask it.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy

# Manifests only, so this dependency layer caches until one changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY . .

EXPOSE 8100

# Apply migrations, then start the web app (see app.py).
CMD ["sh", "-c", "uv run alembic upgrade head && uv run python app.py"]
