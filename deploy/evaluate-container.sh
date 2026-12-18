#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sed 's|Path(f"evaluation-|Path(f"/tmp/evaluation-|' evaluate.py | docker compose exec -T api python -
docker compose cp api:/tmp/evaluation-ai.json ./evaluation-ai.json
