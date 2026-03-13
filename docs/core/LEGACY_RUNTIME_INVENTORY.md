# LEGACY_RUNTIME_INVENTORY

Дата: 2026-03-09

## Что сейчас относится к legacy-runtime

Текущий боевой runtime-бот пока работает из `src/`:
- `src/index.js`
- `src/transcribe_voice.py`

Именно этот слой сейчас использует:
- `tmp-export/`
- `tmp-voice/`
- `.venv-stt/`

Поэтому эти каталоги пока нельзя удалять или чистить вслепую.
До переключения `ra-trainer-bot.service` на `bot_ai` они считаются частью действующего server runtime.

## Что уже legacy по смыслу, но ещё не выведено из эксплуатации

- `src/index.js` — текущий боевой runtime, но логически устаревший
- `src/transcribe_voice.py` — часть текущего legacy-runtime

## Что уже архивировано правильно

- `docs/archive/backups/*`
- `docs/archive/misc/backend.api.log`
- `docs/archive/misc/bot.log`
- `docs/archive/EXECUTION_RUNLOG.md`
- `docs/archive/PLAN_3_4_DAYS_AUTOMATION_ASSISTANT.md`

## Что нельзя делать до переключения runtime

- удалять `src/`
- удалять `tmp-export/`
- удалять `tmp-voice/`
- удалять `.venv-stt/`
- перепривязывать webhook без плана переключения

## Что можно делать уже сейчас

- держать `src/` помеченным как legacy в документации
- готовить `bot_ai/` как основной runtime
- держать отдельные service/unit файлы и preflight-проверки для будущего переключения
- документировать каждую runtime-зависимость, чтобы потом убрать legacy без риска

## Следующий шаг

После появления рабочего AI backend:
1. прогнать preflight у `bot_ai/`
2. переключить `ra-trainer-bot.service` на `bot_ai`
3. подтвердить production-сценарий
4. только после этого выводить `src/`, `tmp-*` и `.venv-stt/` из роли активного runtime
