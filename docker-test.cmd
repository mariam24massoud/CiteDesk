@echo off
setlocal
cd /d "%~dp0"
docker compose version || exit /b 1
docker compose up -d --build --wait api || exit /b 1
docker compose exec -T api python - < deploy\inside-check.py
