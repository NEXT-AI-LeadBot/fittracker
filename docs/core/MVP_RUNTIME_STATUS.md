# MVP_RUNTIME_STATUS

Дата обновления: 2026-03-09

## Runtime

- Telegram bot service: `ra-trainer-bot.service`
- API service: `fittracker-api.service`
- Current bot process: `node src/index.js`
- Candidate AI bot process: `bot_ai/.venv/bin/python main.py`
- API process: `node backend/server.js`
- Bot port: `3210`
- API port: `3211`
- Public URL: `https://raaipro.com`
- Public panel: `https://raaipro.com/panel`

## Фактический режим

- бот работает в webhook mode
- webhook проходит через nginx на `:3210`
- API работает отдельно как backend для панели и экспорта
- данные хранятся в `backend/data.json`
- PDF и Excel строятся из той же базы данных
- server-side AI bot уже развернут отдельно в `bot_ai/`, но ещё не включён как основной runtime

## Автозапуск

- `ra-trainer-bot.service`: enabled
- `fittracker-api.service`: enabled

## Что подтверждено

- bot service active
- api service active
- панель доступна через production-домен
- PDF export работает
- Excel export работает
- `bot_ai/` компилируется и читает живой API проекта
- `bot_ai/` умеет забирать PDF из production-контура

## Важное ограничение текущего MVP

Сейчас инфраструктура и синхронизация готовы лучше, чем интеллект боевого runtime-бота.
Переключение на AI-runtime пока блокируется отсутствием реального AI backend secret в `bot_ai/.env`.

## Следующий продуктовый слой

1. получить рабочий AI backend для серверного `bot_ai`
2. переключить `ra-trainer-bot.service` на `bot_ai`
3. подтвердить полный сценарий: диктовка -> сохранение -> панель -> PDF / Excel
4. после успешного переключения перевести `src/` в legacy-зону
