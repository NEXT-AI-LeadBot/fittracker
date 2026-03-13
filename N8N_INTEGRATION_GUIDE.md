# Интеграция n8n для FitTracker — Пошаговая инструкция

**Статус:** 🚀 ГОТОВА К РАЗВЁРТЫВАНИЮ  
**Дата:** 2026-03-13 14:05 UTC

---

## ✅ ЧТО УЖЕ СДЕЛАНО

### Слой 1: n8n service (Python)

Создан `bot_ai/services/n8n_service.py`:
- ✅ `send_to_n8n()` — отправить в n8n (ждёт ответ)
- ✅ `send_to_n8n_async()` — отправить БЕЗ ожидания (fire-and-forget)
- ✅ `format_n8n_result()` — форматировать ответ для Telegram

### Слой 2: Конфигурация

- ✅ Добавлен в `config.py`: `N8N_WEBHOOK_URL`
- ✅ Добавлен в `.env`: `N8N_WEBHOOK_URL=http://127.0.0.1:5678/webhook/fittracker-trainer`
- ✅ Экспортирован в `services/__init__.py`

### Слой 3: n8n сервер

- ✅ n8n работает на http://127.0.0.1:5678 (PID 1623430)
- ✅ Готов к созданию workflows

---

## 📝 ШАГ 1: Создать n8n Workflow (В БРАУЗЕРЕ)

### 1.1 Открыть n8n

Перейти на: **http://127.0.0.1:5678**

### 1.2 Создать новый Workflow

Нажать: **Create Workflow** → **Blank workflow**

### 1.3 Добавить Webhook Trigger

```
1. Нажать "+" (Add Node)
2. Найти "Webhook"
3. Выбрать "Webhook" node
4. Метод: POST
5. Path: /fittracker-trainer
6. Нажать "Save"
7. Нажать "Listen" (красная кнопка)
```

**URL webhook** будет: `http://127.0.0.1:5678/webhook/fittracker-trainer`

### 1.4 Добавить DeepSeek HTTP Request Node

```
1. Нажать "+" после Webhook
2. Найти "HTTP Request"
3. Выбрать "HTTP Request"

Настройки:
- Authentication: "Generic Credential Key/Value"
- Method: POST
- URL: https://api.deepseek.com/chat/completions
- Headers:
  - Authorization: Bearer sk-82bec24556bc491db0c3e126c93d38b7
  - Content-Type: application/json

Body (JSON):
{
  "model": "deepseek-chat",
  "messages": [
    {
      "role": "user",
      "content": "Parse this trainer message and return JSON:\n{{ $json.message }}\n\nReturn only JSON:\n{\"client_name\": \"...\", \"exercise\": \"...\", \"weight\": ..., \"reps\": ..., \"sets\": ...}"
    }
  ],
  "temperature": 0.2
}

4. Нажать "Test" → "Send Test Request"
```

### 1.5 Добавить JSON Extractor

```
1. Нажать "+" после HTTP Request
2. Найти "JSONata"
3. Выбрать "JSONata"

Expression:
{
  "client_name": $json.choices[0].message.content | parseJson().client_name,
  "exercise": $json.choices[0].message.content | parseJson().exercise,
  "weight": $json.choices[0].message.content | parseJson().weight,
  "reps": $json.choices[0].message.content | parseJson().reps,
  "sets": $json.choices[0].message.content | parseJson().sets
}

4. Нажать "Test"
```

### 1.6 Добавить Google Sheets Node (опционально)

```
1. Нажать "+" после JSONata
2. Найти "Google Sheets"
3. Выбрать "Google Sheets"

Настройки:
- Authenticate: Нажать "Authenticate" → Авторизоваться в Google
- Operation: "Append Row"
- Spreadsheet: "FitTracker Data" (выбрать из списка)
- Sheet: "Workouts"

4. Нажать "Configure Fields"
5. Добавить столбцы:
   - date: {{ now() }}
   - trainer_id: {{ $json.user_id }}
   - client_name: {{ $json.client_name }}
   - exercise: {{ $json.exercise }}
   - weight: {{ $json.weight }}
   - reps: {{ $json.reps }}
   - sets: {{ $json.sets }}

6. Нажать "Test"
```

### 1.7 Добавить HTTP Request для FastAPI

```
1. Нажать "+" после Google Sheets
2. Найти "HTTP Request"
3. Выбрать "HTTP Request"

Настройки:
- Method: POST
- URL: http://127.0.0.1:3301/api/save-workout
- Headers:
  - Content-Type: application/json

Body:
{
  "client_name": {{ $json.client_name }},
  "exercise": {{ $json.exercise }},
  "weight": {{ $json.weight }},
  "reps": {{ $json.reps }},
  "sets": {{ $json.sets }},
  "date": {{ now() }}
}

4. Нажать "Test"
```

### 1.8 Сохранить Workflow

```
1. Нажать "Save" (левый верхний угол)
2. Назвать: "FitTracker Trainer Message"
3. Нажать "Save" → "Active" (green toggle)
```

---

## 📝 ШАГ 2: Протестировать Workflow

### 2.1 Создать Google Sheet (если ещё не создана)

```
1. Открыть https://sheets.google.com
2. Create → Blank spreadsheet
3. Переименовать: "FitTracker Data"
4. Лист 1: "Workouts"
5. Заголовки:
   date | trainer_id | client_name | exercise | weight | reps | sets
```

### 2.2 Тестировать через Postman или curl

```bash
curl -X POST http://127.0.0.1:5678/webhook/fittracker-trainer \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 123,
    "message": "Иван Петров жим 20кг 10 раз 3 подхода",
    "timestamp": "2026-03-13T14:05:00Z"
  }'
```

**Ожидаемый результат:**
- Google Sheet добавит строку
- Ответ: `{"status": "ok"}`

### 2.3 Тестировать через Telegram бота

Отправить боту:
```
"Иван Петров, жим 20кг 10 раз 3 подхода"
```

Бот должен ответить:
```
✅ Записано:
👤 Иван Петров
🏋️ жим: 20kg x 10 x 3
```

---

## 📝 ШАГ 3: Подключить к Telegram боту

### 3.1 Обновить handlers/messages.py

(Уже подготовлено в `n8n_service.py`)

Нужно добавить вызов в функцию `process_text`:

```python
from services import send_to_n8n, format_n8n_result

async def process_text(msg: Message, text: str):
    # ... существующий код ...
    
    # ДОБАВИТЬ:
    result = await send_to_n8n(
        user_id=msg.from_user.id,
        message_text=text,
        trainer_id=tid
    )
    
    if result.get("success"):
        formatted = format_n8n_result(result)
        await msg.answer(formatted)
    else:
        await msg.answer(f"❌ {result.get('error')}")
```

### 3.2 Перезагрузить бот

```bash
systemctl restart ra-trainer-bot.service
```

### 3.3 Проверить логи

```bash
journalctl -u ra-trainer-bot.service -f
```

---

## ✅ ИТОГОВЫЙ WORKFLOW (ЧТО ПРОИСХОДИТ)

```
Telegram Bot (тренер пишет):
"Иван Петров, жим 20кг 10 раз 3 подхода"
    ↓
n8n_service.py отправляет в webhook
    ↓
n8n Webhook Trigger получает
    ↓
n8n DeepSeek HTTP Request парсит
    ↓
n8n JSONata извлекает структуру
    ↓
n8n Google Sheets Node добавляет строку
    ↓
n8n FastAPI Node сохраняет в backend/data.json
    ↓
React Panel показывает обновление
```

---

## 🔧 ТРАББЛШУТИНГ

### Webhook не работает

```bash
# Проверить что n8n слушит
curl http://127.0.0.1:5678/health

# Если ошибка → перезагрузить n8n
systemctl restart n8n.service

# Или через docker
docker restart n8n
```

### Google Sheets ошибка (401)

```
Решение:
1. Нажать "Reauthenticate" в Google Sheets node
2. Авторизоваться в Google заново
3. Выбрать нужный аккаунт
4. Разрешить доступ
```

### DeepSeek ошибка (401)

```
Проверить что ключ правильный:
sk-82bec24556bc491db0c3e126c93d38b7

Если не работает:
1. В n8n → HTTP Request node
2. Нажать "Add Credential"
3. Выбрать "Generic Credential Key/Value"
4. Key: Authorization
5. Value: Bearer sk-82bec24556bc491db0c3e126c93d38b7
```

---

## 📊 STATUS DASHBOARD

Чтобы следить за выполнением workflows:

```
n8n → Executions (левая панель)
```

Там видны:
- ✅ Успешные
- ❌ Ошибки
- ⏳ В процессе

---

## 🚀 ДЕПЛОЙ НА PRODUCTION

Когда всё тестируется:

```bash
# 1. Сохранить workflow в n8n
# 2. Убедиться что "Active" включен (green toggle)
# 3. Перезагрузить бота
systemctl restart ra-trainer-bot.service

# 4. Монитор логи
journalctl -u ra-trainer-bot.service -f

# 5. Отправить тестовое сообщение боту
# (оно должно попасть в Google Sheets)
```

---

*Интеграция готова! Наталья Равильевна, следуй пошаговым инструкциям выше (ШАГ 1-3) и всё заработает.*
