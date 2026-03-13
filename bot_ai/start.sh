#!/usr/bin/env bash
set -euo pipefail

ROOT="/root/.openclaw/workspace/projects/автоматизация-для-сергея/bot_ai"
cd "$ROOT"

if [ ! -x ".venv/bin/python" ]; then
  echo "ERROR: missing bot_ai virtualenv (.venv/bin/python)"
  exit 1
fi

exec ./.venv/bin/python main.py
