#!/bin/sh
set -eu
ollama serve &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for i in $(seq 1 60); do
  if ollama list >/dev/null 2>&1; then break; fi
  sleep 1
done
if [ "${1:-}" = preload ]; then
  ollama pull qwen2.5:3b
  ollama pull nomic-embed-text
else
  ollama show qwen2.5:3b >/dev/null
  ollama show nomic-embed-text >/dev/null
  exec python -m uvicorn app.cloud:app --host 0.0.0.0 --port 8000 --no-access-log
fi
