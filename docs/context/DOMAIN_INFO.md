# Домен для FitTracker бота

**Домен:** raaipro.com  
**Дата получения:** до 2026-03-08  
**Назначение:** Production-хостинг FitTracker Telegram-бота (@RA_AI_TRAINER_BOT)

## Текущий статус
- VPS: 72.56.123.22 (ams-1-vm-dcx3)
- Бот запущен на порту 3210 (systemd-сервис `ra-trainer-bot.service`)
- Домен получен, требует привязки к VPS

## Следующие шаги
1. Привязать домен raaipro.com к IP 72.56.123.22 (DNS A-запись)
2. Настроить nginx reverse proxy (raaipro.com → localhost:3210)
3. Установить SSL-сертификат (Let's Encrypt)
4. Переключить бота на webhook вместо polling
5. Финальный тест с Сергеем

## Proof фиксации
- Файл создан: 2026-03-08 08:19 UTC
- Записано в память: memory/2026-03-08.md
