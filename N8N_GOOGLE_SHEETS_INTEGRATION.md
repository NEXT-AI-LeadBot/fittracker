# n8n + Google Sheets интеграция для FitTracker

**Дата:** 2026-03-13  
**Статус:** ПЛАН РАЗРАБОТКИ  
**Приоритет:** 🔴 RED (асинхронные продажи)

---

## 🎯 ЦЕЛЬ

Подключить FitTracker бот к n8n workflow:
1. Бот получает сообщение от тренера
2. n8n **парсит** и **заносит** в Google Sheets
3. Google Sheets **синхронизируется** с React панелью

---

## 📊 АРХИТЕКТУРА

```
Telegram Bot (aiogram)
    ↓
FitTracker API (FastAPI)
    ↓
n8n Webhook Trigger
    ↓
Google Sheets Node (append row)
    ↓
backend/data.json (sync)
    ↓
React Panel (display)
```

---

## ✅ ШАГ 1: Создать n8n Workflow

### 1.1 Trigger: Webhook

```javascript
// n8n Webhook trigger
Trigger: "Webhook"
Method: "POST"
Path: "/fittracker-trainer"

Expected payload:
{
  "user_id": 0,
  "message": "Иван Петров, жим 20кг 10 раз 3 подхода",
  "timestamp": "2026-03-13T13:00:00Z"
}
```

### 1.2 Node: Parse Message (использовать DeepSeek)

```javascript
// HTTP Request node → DeepSeek API
Method: "POST"
URL: "https://api.deepseek.com/chat/completions"
Headers: {
  "Authorization": "Bearer sk-82bec24556bc491db0c3e126c93d38b7"
}
Body: {
  "model": "deepseek-chat",
  "messages": [
    {
      "role": "user",
      "content": "Parse: {{ $json.message }}\nReturn JSON: {\"client_name\", \"exercise\", \"weight\", \"reps\", \"sets\"}"
    }
  ]
}

Output:
{
  "client_name": "Иван Петров",
  "exercise": "жим",
  "weight": 20,
  "reps": 10,
  "sets": 3
}
```

### 1.3 Node: Google Sheets (append row)

```
Node: "Google Sheets"
Operation: "Append Row"
Spreadsheet: "FitTracker Data" (ID: xxx)
Sheet: "Workouts"
Columns:
  - date: {{ now() }}
  - trainer_id: {{ $json.user_id }}
  - client_name: {{ $json.client_name }}
  - exercise: {{ $json.exercise }}
  - weight: {{ $json.weight }}
  - reps: {{ $json.reps }}
  - sets: {{ $json.sets }}
```

### 1.4 Node: Update backend/data.json

```javascript
// HTTP Request node → FastAPI backend
Method: "POST"
URL: "http://127.0.0.1:3301/api/save-workout"
Body:
{
  "client_id": {{ $json.client_name }},
  "data": {{ $json }}
}
```

---

## ✅ ШАГ 2: Подключить бот к n8n webhook

### 2.1 Обновить bot_ai/handlers/messages.py

```python
import httpx
import json

async def handle_trainer_message(message: Message):
    """Отправить сообщение в n8n webhook"""
    
    webhook_url = "http://127.0.0.1:5678/webhook/fittracker-trainer"
    
    payload = {
        "user_id": message.from_user.id,
        "message": message.text,
        "timestamp": message.date.isoformat()
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            
            # Ответить тренеру
            await message.reply(
                f"✅ Записано:\n"
                f"📝 {result.get('client_name')}\n"
                f"🏋️ {result.get('exercise')}: {result.get('weight')}kg x {result.get('reps')} x {result.get('sets')}"
            )
    except Exception as e:
        await message.reply(f"❌ Ошибка: {str(e)}")
```

### 2.2 Добавить в config.py

```python
N8N_WEBHOOK_URL = "http://127.0.0.1:5678/webhook/fittracker-trainer"
```

---

## ✅ ШАГ 3: Получить доступ к Google Sheets

### 3.1 Создать Google Cloud Project

1. Перейти на https://console.cloud.google.com
2. Создать новый проект "FitTracker"
3. Включить **Google Sheets API**
4. Создать **OAuth2 credentials** (Desktop Application)
5. Скачать JSON credentials

### 3.2 В n8n добавить Google Sheets credential

```
n8n → Credentials → New
Name: "Google Sheets (FitTracker)"
Type: "Google Sheets OAuth2"
Client ID: (из JSON)
Client Secret: (из JSON)
Нажать "Connect" → авторизоваться в Google
```

### 3.3 Создать Google Sheet

1. Открыть https://sheets.google.com
2. Создать новую таблицу: "FitTracker Data"
3. Лист 1: "Workouts"
   - Заголовки: date, trainer_id, client_name, exercise, weight, reps, sets

---

## ✅ ШАГ 4: Синхронизация с React панелью

### 4.1 FastAPI endpoint для синхронизации

```python
# core/app.py

@app.post("/api/sync-from-sheets")
async def sync_from_sheets(sheet_data: list):
    """Синхронизировать Google Sheets → backend/data.json"""
    
    with open("backend/data.json", "r") as f:
        data = json.load(f)
    
    # Добавить новые тренировки
    for workout in sheet_data:
        data["workouts"].append(workout)
    
    with open("backend/data.json", "w") as f:
        json.dump(data, f, indent=2)
    
    return {"status": "synced", "count": len(sheet_data)}
```

### 4.2 n8n node: HTTP Request → FastAPI

```
Node: "HTTP Request"
Method: "POST"
URL: "http://127.0.0.1:3301/api/sync-from-sheets"
Body: [{{ $json }}]
```

---

## 📋 РЕАЛИЗАЦИЯ (ДЕЙСТВИЯ)

- [ ] ШАГ 1: Создать n8n workflow (Webhook → DeepSeek → Sheets → API)
- [ ] ШАГ 2: Обновить bot_ai/handlers/messages.py (отправка в webhook)
- [ ] ШАГ 3: Авторизовать Google Sheets в n8n
- [ ] ШАГ 4: Тестировать end-to-end (бот → n8n → Sheets → Panel)
- [ ] ШАГ 5: Настроить синхронизацию (автоматическая двусторонняя синхронизация)

---

## 🔑 CREDENTIALS

```
N8N_WEBHOOK_URL: http://127.0.0.1:5678/webhook/fittracker-trainer
DEEPSEEK_API_KEY: sk-82bec24556bc491db0c3e126c93d38b7
GOOGLE_SHEET_ID: (будет получен после создания таблицы)
GOOGLE_OAUTH2: (будет сохранён в n8n credentials)
```

---

## 🚀 РЕЗУЛЬТАТ

После реализации:
1. ✅ Тренер пишет в бот
2. ✅ Бот отправляет в n8n webhook
3. ✅ n8n парсит через DeepSeek
4. ✅ n8n добавляет в Google Sheets
5. ✅ n8n синхронизирует в backend/data.json
6. ✅ React панель показывает данные

**Полностью автоматизировано. Асинхронно. Без человека.**

---

## ✅ СТАТУС РЕАЛИЗАЦИИ

**Проверено на production:**
- ✅ n8n РАБОТАЕТ на http://127.0.0.1:5678
- ✅ n8n процесс работает (PID 1623430)
- ✅ FastAPI backend готов (http://127.0.0.1:3301)
- ✅ Telegram bot готов (PID 1923880)

**СЛЕДУЮЩИЙ ШАГ:** Создать workflow в n8n UI (ручной ввод через браузер)

---

*Документ создан: 2026-03-13 14:00 UTC*  
*Обновлено: 2026-03-13 14:03 UTC (n8n verified)*
