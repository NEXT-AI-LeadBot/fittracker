#!/usr/bin/env bash
set -euo pipefail

ROOT="/root/.openclaw/workspace/projects/автоматизация-для-сергея/bot_ai"
cd "$ROOT"

fail() {
  echo "FAIL: $1"
  exit 1
}

[ -f ".env" ] || fail ".env missing"
[ -x ".venv/bin/python" ] || fail ".venv/bin/python missing"
[ -f "main.py" ] || fail "main.py missing"
[ -d "handlers" ] || fail "handlers missing"
[ -d "services" ] || fail "services missing"
[ -d "db" ] || fail "db missing"

BOT_TOKEN="$(grep '^BOT_TOKEN=' .env | cut -d= -f2-)"
APP_API_BASE_URL="$(grep '^APP_API_BASE_URL=' .env | cut -d= -f2-)"
REPORT_BASE_URL="$(grep '^REPORT_BASE_URL=' .env | cut -d= -f2-)"
AI_PROVIDER="$(grep '^AI_PROVIDER=' .env | cut -d= -f2-)"
ANTHROPIC_KEY="$(grep '^ANTHROPIC_KEY=' .env | cut -d= -f2-)"
OPENAI_KEY="$(grep '^OPENAI_KEY=' .env | cut -d= -f2-)"
OPENAI_BASE_URL="$(grep '^OPENAI_BASE_URL=' .env | cut -d= -f2-)"
OPENAI_MODEL="$(grep '^OPENAI_MODEL=' .env | cut -d= -f2-)"
GEMINI_API_KEY="$(grep '^GEMINI_API_KEY=' .env | cut -d= -f2-)"
GEMINI_MODEL="$(grep '^GEMINI_MODEL=' .env | cut -d= -f2-)"

[ -n "$BOT_TOKEN" ] || fail "BOT_TOKEN empty"
[ -n "$APP_API_BASE_URL" ] || fail "APP_API_BASE_URL empty"
[ -n "$REPORT_BASE_URL" ] || fail "REPORT_BASE_URL empty"
[ -n "$AI_PROVIDER" ] || fail "AI_PROVIDER empty"

if [ "$AI_PROVIDER" = "anthropic" ]; then
  if [ -z "$ANTHROPIC_KEY" ]; then
    fail "ANTHROPIC_KEY empty"
  fi
elif [ "$AI_PROVIDER" = "gemini" ]; then
  [ -n "$GEMINI_API_KEY" ] || fail "GEMINI_API_KEY empty"
  [ -n "$GEMINI_MODEL" ] || fail "GEMINI_MODEL empty"
else
  [ -n "$OPENAI_KEY" ] || fail "OPENAI_KEY empty for openai provider"
  [ -n "$OPENAI_BASE_URL" ] || fail "OPENAI_BASE_URL empty"
  [ -n "$OPENAI_MODEL" ] || fail "OPENAI_MODEL empty"
  [ "$OPENAI_BASE_URL" != "ВСТАВИТЬ_OPENAI_COMPATIBLE_BASE_URL" ] || fail "OPENAI_BASE_URL placeholder"
  [ "$OPENAI_MODEL" != "ВСТАВИТЬ_MODEL_NAME" ] || fail "OPENAI_MODEL placeholder"
fi

./.venv/bin/python -m py_compile main.py config.py handlers/*.py services/*.py db/*.py utils/*.py >/dev/null

echo "OK: bot_ai preflight passed"
