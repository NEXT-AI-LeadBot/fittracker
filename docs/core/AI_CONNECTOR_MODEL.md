# AI_CONNECTOR_MODEL

Дата: 2026-03-09

## Принцип

AI backend не является ядром продукта.
Ядро продукта — это серверный FitTracker-контур:
- база
- панель
- PDF
- Excel
- Telegram bot runtime

AI backend — это подключаемый trainer-specific connector.

## Правильная модель

- у каждого тренера может быть свой AI-контур
- у каждого тренера может быть свой аккаунт
- у каждого тренера могут быть свои лимиты и своя авторизация
- общий серверный продуктовый каркас остаётся один

## Что это значит practically

Не должно быть модели:
- один общий AI-аккаунт на всех тренеров
- один общий расход токенов на всех клиентов
- один общий хаотичный OpenClaw-контур как единственная точка интеллекта

Должна быть модель:
- один product core
- отдельный AI connector на тренера
- trainer-specific auth
- trainer-specific limits

## Роли в архитектуре

### Product Core

- `backend/data.json`
- `backend/`
- `app/`
- `templates/`
- `PDF/Excel export`
- `ra-trainer-bot.service`

### AI Connector

- provider selection
- account/session/auth data
- model routing
- parsing of trainer speech
- advice generation

## Что хранится в проекте

В проекте хранится только каркас подключения:
- provider type
- base URL
- model name
- технические параметры connector-а

Секреты и trainer-specific auth должны подставляться отдельно.

## Текущий вывод для этого проекта

- `bot_ai/` остаётся каноническим AI runtime-каркасом.
- Он не должен жёстко зависеть от одного общего `Anthropic` ключа.
- Основной целевой режим: OpenAI-compatible / account-based connector.
- `Anthropic` допустим только как временный или опциональный backend, но не как единственный канон продукта.

## Следствие для документации

Во всех core-документах нужно держать мысль:
- проект один
- product core один
- AI-контуры могут быть разными у разных тренеров
- это не другой проект, а другой подключаемый connector
