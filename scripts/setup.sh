#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

echo "==> Creating venv (if not exists)"
if [ ! -d "venv" ]; then
  python3 -m venv venv
fi

echo "==> Installing requirements"
source venv/bin/activate
pip install -U pip
pip install -r requirements.txt

echo "==> Creating .env (if not exists)"
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env from .env.example"
else
  echo ".env already exists; keeping it."
fi

echo
echo "Done."
echo "Next:"
echo "  1) Ensure Ollama is listening on 127.0.0.1:11435 (see README)."
echo "  2) Run: source venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 11434"
echo
