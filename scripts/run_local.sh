#!/usr/bin/env bash
# The backend straight on this computer, for working on it. In other terminals:
#   docker compose -f docker/docker-compose.yml up -d     database, vector store, voice
#   cd frontend && npm run dev                            the web app, on http://localhost:3000
# Migrations run by themselves at startup.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -f docker/.env ]; then set -a; . docker/.env; set +a; fi
model="${NOVA_MAIN_MODEL:-qwen2.5:7b}"
export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://nova:${POSTGRES_PASSWORD:-nova}@127.0.0.1:5480/nova}"
export CHROMA_HOST=127.0.0.1 CHROMA_PORT=8091
export KOKORO_URL=http://127.0.0.1:8880
export STT_URL=http://127.0.0.1:8881
export OLLAMA_BASE_URL="${OLLAMA_BASE_URL:-http://127.0.0.1:11434}"

if ! have=$(curl -fsS -m 5 "$OLLAMA_BASE_URL/api/tags"); then
  echo "Ollama is not answering at $OLLAMA_BASE_URL. Start it, then run this again." >&2
  exit 1
fi
for needed in "$model" nomic-embed-text; do
  case "$have" in *"\"$needed"*) ;; *) echo "Missing model. Run: ollama pull $needed" >&2; exit 1 ;; esac
done

exec "${PY:-.venv/bin/python}" -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
