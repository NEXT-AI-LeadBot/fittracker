"""
Конфигурация — все настройки из переменных окружения
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / '.env')

BOT_TOKEN = os.getenv("BOT_TOKEN", "ВАШ_ТОКЕН_БОТА")
ANTHROPIC_KEY = os.getenv("ANTHROPIC_KEY", "")
OPENAI_KEY = os.getenv("OPENAI_KEY", "")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", os.getenv("GOOGLE_API_KEY", ""))
AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini")
AI_MODEL = os.getenv("AI_MODEL", "claude-sonnet-4-20250514")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
APP_API_BASE_URL = os.getenv("APP_API_BASE_URL", "")
APP_AUTH_COOKIE = os.getenv("APP_AUTH_COOKIE", os.getenv("REPORT_AUTH_COOKIE", ""))
APP_AUTH_HEADER_NAME = os.getenv("APP_AUTH_HEADER_NAME", "")
APP_AUTH_HEADER_VALUE = os.getenv("APP_AUTH_HEADER_VALUE", "")
REPORT_BASE_URL = os.getenv("REPORT_BASE_URL", "")
REPORT_AUTH_COOKIE = os.getenv("REPORT_AUTH_COOKIE", "")
REPORT_AUTH_HEADER_NAME = os.getenv("REPORT_AUTH_HEADER_NAME", "")
REPORT_AUTH_HEADER_VALUE = os.getenv("REPORT_AUTH_HEADER_VALUE", "")
TRAINER_IDS_STR = os.getenv("TRAINER_IDS", "")
TRAINER_IDS = [int(x) for x in TRAINER_IDS_STR.split(",") if x.strip() and x.strip() != "0"] if TRAINER_IDS_STR else []
APP_DB = os.getenv("APP_DB", "fittracker.db")
TRAINER_LOGIN = os.getenv("TRAINER_LOGIN", "superadmin")
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://127.0.0.1:5678/webhook/fittracker-trainer")
