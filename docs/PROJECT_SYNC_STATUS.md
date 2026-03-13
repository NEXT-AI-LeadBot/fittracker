# PROJECT_SYNC_STATUS

## Что уже синхронизировано

- Серверная копия проекта признана канонической для production и данных.
- Локальная копия бота работает только как рабочая копия и резерв.
- Реальный `BOT_TOKEN` взят из проектного контура и подставлен в локальный `.env`.
- Канонические документы проекта синхронизированы локально и на сервере:
  - `docs/PROJECT_MAP.md`
  - `docs/core/STATUS.md`
  - `docs/core/CLEANUP_CHECKLIST.md`
  - `docs/core/LEGACY_RUNTIME_INVENTORY.md`
  - `docs/core/RUNTIME_CLEANUP_POLICY.md`
  - `docs/core/ARCHIVE_POLICY.md`
  - `docs/core/AI_CONNECTOR_MODEL.md`
  - `docs/core/DOCUMENTATION_STANDARD.md`
  - `docs/core/REQUIREMENTS_FROM_CALL.md`
  - `docs/core/MVP_RUNTIME_STATUS.md`
  - `docs/core/BOT_ACCEPTANCE.md`
  - `docs/WORKING_CHECKLIST.md`
- На сервер развёрнут отдельный каталог `bot_ai/` как кандидат на замену текущего runtime-бота.
- Из `bot_ai/` убраны дублирующие `docs/*` и `__pycache__`-хвосты.
- Серверный `bot_ai` уже умеет:
  - понимать запись / совет / запрос отчёта
  - читать и писать данные через API проекта
  - скачивать PDF/Excel из приложения
  - отправлять файл в Telegram

## Что остаётся разным

- Боевой серверный runtime-бот пока `Node.js` в `src/index.js`.
- Канонический AI-бот сейчас живёт в `bot_ai/` на сервере и в локальной резервной копии.
- `tmp-export/`, `tmp-voice/` и `.venv-stt/` пока относятся к активному legacy-runtime и не должны удаляться до переключения сервиса.
- На сервере архивная зона ещё содержит старые бэкапы и лог-хвосты в `docs/archive/`.

## Канонический бот-слой

Для ИИ-слоя за основу берётся бот из `fittracker_bot.zip`, уже развернутый на сервере в `bot_ai/`, а не старый шаблонный runtime в `src/index.js`.

## Блокер запуска AI

`bot_ai` уже переведён на account-based/OpenAI-compatible конфигурационный каркас.
Для реального запуска не хватает trainer-specific account данных в `bot_ai/.env`.

## Следующая цель

Свести серверный `bot_ai` и production runtime в один контур так, чтобы:
- один бот работал как личный ассистент тренера `24/7`,
- использовал единый источник данных проекта,
- умел сохранять записи, давать советы и отправлять PDF/Excel,
- работал как основной серверный механизм без зависимости от ПК.
