#!/usr/bin/env bash
# Development environment setup script
set -euo pipefail

echo "==> Creating Python virtual environment"
python3 -m venv venv
source venv/bin/activate

echo "==> Installing dependencies"
pip install --upgrade pip
pip install -r requirements.txt

echo "==> Installing Playwright browsers"
playwright install chromium

echo "==> Copying .env.example to .env (if needed)"
[ -f .env ] || cp .env.example .env

echo "==> Starting Docker services"
docker-compose up -d

echo "==> Done. Activate venv with: source venv/bin/activate"
