# Proof развёртывания на сервере
**Дата:** 2026-03-08 08:06 UTC

## Статус
✅ Бот `@RA_AI_TRAINER_BOT` запущен на VPS (ams-1-vm-dcx3) и работает

## Детали запуска
- **PID:** 1257658 (systemd)
- **Сервис:** `ra-trainer-bot.service` (autostart enabled)
- **Порт панели:** 3210
- **Health check:** http://localhost:3210/health → `{"ok":true}`
- **Панель:** http://localhost:3210/panel

## Проверки
```bash
$ systemctl status ra-trainer-bot.service
● ra-trainer-bot.service - RA AI Trainer Bot (FitTracker Telegram)
     Loaded: loaded (/etc/systemd/system/ra-trainer-bot.service; enabled)
     Active: active (running)
   Main PID: 1257658 (node)

$ curl http://localhost:3210/health
{"ok":true}

$ curl https://api.telegram.org/bot<redacted>/getMe
{"result":{"username":"RA_AI_TRAINER_BOT"}}
```

## Следующие шаги
1. Привязать домен к VPS (72.56.123.22)
2. Настроить nginx reverse proxy на порт 3210
3. Переключить бота на webhook (вместо polling)
4. Финальный тест с Сергеем

## Автозапуск
Сервис включён в автозапуск:
```bash
systemctl enable ra-trainer-bot.service
```

При перезагрузке VPS бот запустится автоматически.
