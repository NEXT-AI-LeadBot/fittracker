# Проект: Автоматизация для Сергея (FitTracker)

Единая точка входа по проекту Сергея.

## Что это

Система для фитнес-тренера:
- Telegram-бот тренера
- веб-панель
- единая база клиентов и записей
- экспорт PDF / Excel

## Канон проекта

- Серверная копия проекта — основной production-контур и единственный источник живой базы.
- ПК — рабочая копия и резерв для разработки, проверки и восстановления.
- Все архитектурные решения должны в итоге сходиться в серверный контур `24/7`.

## Где читать проект

1. `README.md`
2. `docs/PROJECT_MAP.md`
3. `docs/WORKING_CHECKLIST.md`
4. `docs/PROJECT_SYNC_STATUS.md`
5. `docs/core/STATUS.md`
6. `docs/core/CLEANUP_CHECKLIST.md`
7. `docs/core/LEGACY_RUNTIME_INVENTORY.md`
8. `docs/core/RUNTIME_CLEANUP_POLICY.md`
9. `docs/core/ARCHIVE_POLICY.md`
10. `docs/core/AI_CONNECTOR_MODEL.md`
11. `docs/core/REQUIREMENTS_FROM_CALL.md`
12. `docs/core/MVP_RUNTIME_STATUS.md`
13. `docs/core/BOT_ACCEPTANCE.md`
14. `docs/core/ARCHITECTURE_TARGET.md`

## Структура

- `docs/core/` — актуальные рабочие документы
- `docs/context/` — контекст звонка, таблиц и решений
- `docs/proof/` — proof деплоя и тестов
- `docs/archive/` — старые runlog/планы/бэкапы
- `src/` — текущий боевой runtime-бот
- `bot_ai/` — канонический AI-слой бота, подготовленный к замене runtime
- `backend/` — API, данные, экспорт
- `app/` — панель
- `templates/` — боевой шаблон Excel для экспорта
- `assets/templates/` — старые/вспомогательные шаблоны и демо-таблицы
- `assets/samples/` — примеры готовых файлов
- `scripts/build/` — генераторы и вспомогательные build-скрипты
- `data/` — вспомогательные данные

## Runtime

- Production URL: `https://raaipro.com`
- Panel: `https://raaipro.com/panel`
- Bot: `@RA_AI_TRAINER_BOT`
- Bot service: `ra-trainer-bot.service`
- API service: `fittracker-api.service`

## Источник правды

- Основные данные: `backend/data.json`
- Бот, панель, PDF и Excel должны работать от одной базы.

## Правило чтения

Если задача не про историю проекта:
- не читать `docs/proof/*`
- не читать `docs/archive/*`
- начинать только с `docs/core/*`
