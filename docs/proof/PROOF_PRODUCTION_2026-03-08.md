# Proof production-деплоя

**Дата:** 2026-03-08 08:24 UTC  
**Домен:** https://raaipro.com

## ✅ Выполнено

### 1. DNS
- A-запись: raaipro.com → 72.56.123.22
- Проверка: `dig +short raaipro.com @8.8.8.8` → 72.56.123.22

### 2. Nginx reverse proxy
- Конфиг: `/etc/nginx/sites-available/raaipro`
- HTTP → HTTPS редирект
- Proxy: https://raaipro.com → localhost:3210

### 3. SSL-сертификат (Let's Encrypt)
- Сертификат: `/etc/letsencrypt/live/raaipro.com/fullchain.pem`
- Expires: 2026-06-06
- Auto-renewal: включён (certbot systemd timer)

### 4. Telegram webhook
- URL: https://raaipro.com/bot<redacted>
- Статус: активен, pending_update_count = 0
- Режим: webhook (не polling)

### 5. Бот работает
- Systemd-сервис: `ra-trainer-bot.service` (enabled, autostart)
- PID: 1261123
- Health: https://raaipro.com/health → `{"ok":true}`
- Панель: https://raaipro.com/panel → работает
- Telegram: @RA_AI_TRAINER_BOT активен

## Проверки

```bash
# DNS
$ dig +short raaipro.com
72.56.123.22

# HTTPS
$ curl -s https://raaipro.com/health
{"ok":true}

# Webhook
$ curl -s "https://api.telegram.org/bot<TOKEN>/getWebhookInfo" | jq .result.url
"https://raaipro.com/bot<TOKEN>"

# Systemd
$ systemctl status ra-trainer-bot.service
● ra-trainer-bot.service - RA AI Trainer Bot
     Active: active (running)
```

## Доступ

- **Бот:** https://t.me/RA_AI_TRAINER_BOT
- **Панель:** https://raaipro.com/panel
- **Health:** https://raaipro.com/health

## Автообновление SSL

Certbot настроен на автопродление сертификата (systemd timer).  
Проверка: `systemctl list-timers | grep certbot`

## Готово к production

Бот работает 24/7 на домене raaipro.com с HTTPS и webhook.  
Автозапуск при перезагрузке VPS включён.
