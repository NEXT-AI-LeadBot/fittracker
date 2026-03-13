# DEPLOYMENT — Развёртывание FitTracker бота на production

**Дата:** 2026-03-13  
**Статус:** READY TO DEPLOY  

---

## ШАГ 1: Установка зависимостей (выполнено ✅)

```bash
cd /root/.openclaw/workspace/projects/автоматизация-для-сергея/bot_ai
pip install --break-system-packages -r requirements.txt
```

**Статус:** ✅ ВЫПОЛНЕНО

---

## ШАГ 2: Настройка systemd service (ВЫПОЛНИТЬ СЕЙЧАС)

### Для запуска на VPS с sudo:

```bash
sudo bash /root/.openclaw/workspace/projects/автоматизация-для-сергея/SYSTEMD_SETUP.sh
```

Этот скрипт:
1. Копирует `/etc/systemd/system/ra-trainer-bot.service`
2. Перезагружает systemd daemon
3. Включает автозагрузку (auto-start при перезагрузке)
4. Запускает сервис
5. Показывает статус и логи

### Или вручную:

```bash
# Скопировать unit file
sudo cp ra-trainer-bot.service /etc/systemd/system/

# Перезагрузить daemon
sudo systemctl daemon-reload

# Включить auto-start
sudo systemctl enable ra-trainer-bot.service

# Запустить сервис
sudo systemctl start ra-trainer-bot.service

# Проверить статус
sudo systemctl status ra-trainer-bot.service
```

---

## ШАГ 3: Проверка работы

### Статус сервиса:
```bash
systemctl status ra-trainer-bot.service
```

### Смотреть логи:
```bash
# Последние 50 строк
journalctl -u ra-trainer-bot.service -n 50

# Follow mode (реального-времени)
journalctl -u ra-trainer-bot.service -f
```

### Проверить что процесс работает:
```bash
ps aux | grep python3 | grep main.py
```

---

## ШАГ 4: Тестирование

Отправить Сергею тестовое сообщение в Telegram:

```
@RA_AI_TRAINER_BOT: "Иван Петров, жим 20кг 10 раз 3 подхода"
```

**Ожидаемый результат:**
1. Бот получит сообщение
2. Отправит в DeepSeek API
3. Распарсит и заносит в backend/data.json
4. Тренер видит в React панели

---

## ПОЛЕЗНЫЕ КОМАНДЫ

```bash
# Перезагрузить бота
sudo systemctl restart ra-trainer-bot.service

# Остановить бота
sudo systemctl stop ra-trainer-bot.service

# Запустить бота
sudo systemctl start ra-trainer-bot.service

# Отключить auto-start
sudo systemctl disable ra-trainer-bot.service

# Смотреть статус
sudo systemctl status ra-trainer-bot.service

# Смотреть логи последний час
journalctl -u ra-trainer-bot.service --since "1 hour ago"

# Очистить логи
sudo journalctl --vacuum-time=7d
```

---

## ЕСЛИ БОТ НЕ РАБОТАЕТ

### 1. Проверить логи
```bash
journalctl -u ra-trainer-bot.service -n 100
```

### 2. Проверить конфигурацию
- `.env` файл есть и имеет права на чтение
- `DEEPSEEK_API_KEY` установлен
- `BOT_TOKEN` установлен

### 3. Проверить зависимости
```bash
pip list | grep aiogram
pip list | grep httpx
pip list | grep python-dotenv
```

### 4. Запустить бота вручную для отладки
```bash
cd /root/.openclaw/workspace/projects/автоматизация-для-сергея/bot_ai
python3 main.py
```

---

## MONITORING & MAINTENANCE

### Ежедневная проверка
```bash
# Проверить что бот работает
systemctl status ra-trainer-bot.service

# Проверить дисковое пространство
df -h

# Проверить память
free -h
```

### Еженедельная проверка
```bash
# Проверить логи на ошибки
journalctl -u ra-trainer-bot.service --since "1 week ago" | grep ERROR

# Проверить что API работает
curl https://raaipro.com/api/health
```

### Ежемесячная проверка
```bash
# Очистить старые логи
sudo journalctl --vacuum-time=30d

# Перезагрузить сервис для обновления
sudo systemctl restart ra-trainer-bot.service
```

---

## PRODUCTION CHECKLIST

- [x] Зависимости установлены
- [x] DeepSeek API подключен
- [x] Бот тестирован локально
- [x] systemd service создан
- [ ] systemd service установлен (запустить SYSTEMD_SETUP.sh)
- [ ] Бот запущен на production
- [ ] Тестовое сообщение отправлено Сергею
- [ ] Данные появляются в панели
- [ ] Логи чистые (no errors)
- [ ] Auto-start включен

---

## NEXT STEPS

1. Запустить `sudo bash SYSTEMD_SETUP.sh`
2. Проверить статус: `systemctl status ra-trainer-bot.service`
3. Отправить тестовое сообщение Сергею
4. Проверить логи: `journalctl -u ra-trainer-bot.service -f`

---

*Документ создан 2026-03-13 13:14 UTC*
