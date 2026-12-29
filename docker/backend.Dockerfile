# syntax=docker/dockerfile:1
# The backend. Build from the repo root:  docker build -f docker/backend.Dockerfile -t nova-backend .
FROM python:3.12-slim

RUN useradd --create-home --uid 10001 nova && install -d -o nova /data
WORKDIR /app

# Exact versions first: a source-only change does not reinstall them.
COPY requirements.lock .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.lock

COPY --chown=nova:nova . .
USER nova
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
