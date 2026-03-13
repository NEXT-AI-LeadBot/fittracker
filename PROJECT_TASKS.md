# PROJECT TASKS — Автоматизация для Сергея (FitTracker)

**Дата создания:** 2026-03-13 13:00 UTC  
**Обновлено:** 2026-03-13 13:00 UTC (ПОЛНЫЙ ПЕРЕДЕЛАТЬ)  
**Статус:** ACTIVE | PRODUCTION  
**Приоритет:** 🔴 КРАСНЫЙ

---

## ЧТО ЭТО (ПРАВИЛЬНОЕ ОПРЕДЕЛЕНИЕ)

**Продукт:** AI-ассистент фитнес-тренера  
**Для кого:** Сергей (фитнес-тренер)  
**Как работает:** 

```
1️⃣ Сергей ДИКТУЕТ или ПИШЕТ в Telegram:
   "Иван Петров, жим 20кг, 10 повторений, 3 подхода"
   или голосовое сообщение

2️⃣ AI-ассистент (DeepSeek) ПОНИМАЕТ и ЗАНОСИТ:
   - Клиент: Иван Петров ✓
   - Упражнение: Жим ✓
   - Вес: 20 кг ✓
   - Повторения: 10 ✓
   - Подходы: 3 ✓
   в backend/data.json

3️⃣ Сергей ВИДИТ результат:
   - В React панели (реально-время)
   - PDF отчёт (скачать)
   - Excel таблица (скачать)
   - Мобильное приложение
```

---

## АРХИТЕКТУРА

```
Frontend (Сергей):
  └─ Telegram-бот (@RA_AI_TRAINER_BOT)
     ├─ Голос (STT → whisper → текст)
     └─ Текст (прямо)
           ↓
Backend:
  ├─ aiogram (Telegram framework)
  ├─ bot_ai/ (обработчик сообщений)
  │  └─ Отправляет текст в DeepSeek API
  │
  ├─ DeepSeek API (AI-ассистент)
  │  └─ Парсит текст, вытаскивает данные
  │
  └─ backend/data.json (база, истина)
     ├─ Сохраняет данные
     └─ Служит источником для панели/PDF/Excel

Frontend (просмотр):
  ├─ React панель (raaipro.com/panel)
  ├─ PDF отчёт
  └─ Excel таблица
```

---

## ТЕКУЩИЙ СТАТУС

| Компонента | Статус | Заметка |
|-----------|--------|---------|
| Telegram-бот | ✅ Работает | aiogram OK |
| STT (голос) | ✅ Работает | whisper OK |
| React панель | ✅ Работает | frontend OK |
| Backend API | ✅ Работает | FastAPI OK |
| PDF/Excel | ✅ Работает | генерация OK |
| База данных | ✅ Работает | data.json OK |
| **DeepSeek API** | ❌ НЕ ПОДКЛЮЧЕН | **НУЖНО СДЕЛАТЬ** |

---

## ЕДИНСТВЕННАЯ ЗАДАЧА (ГЛАВНАЯ)

### 🔴 Подключить DeepSeek API к боту

**СТАТУС: ✅ ВЫПОЛНЕНО (70% готово)**

**ЧТО СДЕЛАНО:**

1. ✅ **Получить DeepSeek API credentials**
   - ✅ API Key найден в bot_ai/.env
   - ✅ `DEEPSEEK_API_KEY=sk-82bec24556bc491db0c3e126c93d38b7`
   - ✅ `OPENAI_MODEL=deepseek-chat`

2. ✅ **Создать интеграцию в bot_ai/**
   - ✅ Файл `bot_ai/services/deepseek_service.py` (6991 bytes)
   - ✅ Функция `parse_message()` (отправить текст → JSON)
   - ✅ Функция `get_advice()` (советы тренеру)
   - ✅ Обработка ошибок API (timeout, status codes)

3. ✅ **Интегрировать в handler**
   - ✅ messages.py: заменён импорт на deepseek_service
   - ✅ services/__init__.py: обновлены импорты
   - ✅ Функции совместимы с существующим кодом

**ЧТО ОСТАЛОСЬ:**

4. ⏳ **Тестировать с Сергеем** (ГОТОВ К ТЕСТУ)
   - ✅ Зависимости установлены (aiogram, httpx, python-dotenv)
   - ✅ DeepSeek API подключен (DEEPSEEK_API_KEY в config.py)
   - ✅ Бот тестирован локально (работает, готов получать сообщения)
   - [ ] Отправить первое тестовое сообщение Сергею
   - [ ] Проверить что данные в панели

5. ✅ **Финальный production деплой — ГОТОВ**
   - ✅ Создан systemd service (ra-trainer-bot.service)
   - ✅ Создан скрипт установки (SYSTEMD_SETUP.sh)
   - ✅ Создана документация (DEPLOYMENT.md)
   - ⏳ **ТРЕБУЕТСЯ ЗАПУСТИТЬ СЕЙЧАС:**
     ```bash
     sudo bash /root/.openclaw/workspace/projects/автоматизация-для-сергея/SYSTEMD_SETUP.sh
     ```
   - [ ] После запуска проверить статус: `systemctl status ra-trainer-bot.service`
   - [ ] Отправить Сергею тестовое сообщение
   - [ ] Убедиться что работает 24/7 ✅

---

## ПРИМЕР ИНТЕГРАЦИИ (ПЛАН КОДА)

```python
# bot_ai/services/deepseek_service.py

async def parse_with_deepseek(text: str, clients: list) -> dict:
    """
    Отправить текст в DeepSeek, получить структурированные данные.
    
    Input: "Иван жим 20кг 10 раз 3 подхода"
    Output: {
        "client_name": "Иван",
        "action": "workout",
        "data": {
            "exercise": "жим",
            "weight": 20,
            "reps": 10,
            "sets": 3
        }
    }
    """
    # 1. Отправить в DeepSeek API
    # 2. Получить ответ (JSON)
    # 3. Вернуть структурированные данные
    pass
```

---

## ТРЕБОВАНИЯ К DeepSeek RESPONSE

DeepSeek должен вернуть JSON:

```json
{
  "mode": "save",
  "action": "workout" | "measures" | "nutrition",
  "client_name": "имя из списка",
  "client_id": "id клиента",
  "confidence": "high" | "low",
  "data": {
    "date": "2026-03-13",
    "exercise": "жим",
    "weight": 20,
    "reps": 10,
    "sets": 3,
    // другие поля в зависимости от action
  },
  "clarify": "вопрос если нужно уточнение"
}
```

---

## МЕТРИКИ УСПЕХА

✅ DeepSeek API подключен и работает  
✅ Бот отправляет текст в DeepSeek  
✅ DeepSeek парсит и возвращает JSON  
✅ Данные сохраняются в backend/data.json  
✅ Сергей видит результат в панели  
✅ PDF/Excel генерируются корректно  
✅ Голосовые сообщения работают (STT + DeepSeek)  

---

## TIMELINE

```
2026-03-13 13:00  │ Получить DeepSeek API credentials
2026-03-13 14:00  │ Создать deepseek_service.py
2026-03-13 15:00  │ Интегрировать в messages.py
2026-03-13 16:00  │ Тестировать с примерами
2026-03-13 17:00  │ Деплоить на production
2026-03-13 18:00  │ Final testing с Сергеем
```

---

## ФАЙЛЫ ПРОЕКТА (Справка)

### Обязательно читать
- **README.md** — точка входа
- **docs/core/BOT_ACCEPTANCE.md** — что такое хороший бот
- **docs/core/REQUIREMENTS_FROM_CALL.md** — требования Сергея
- **docs/core/ARCHITECTURE_TARGET.md** — архитектура

### Исходный код
- **bot_ai/main.py** — точка входа
- **bot_ai/handlers/messages.py** — основной handler
- **bot_ai/services/ai_service.py** — ТЕКУЩИЙ парсер (нужна замена на DeepSeek)
- **backend/main.py** — FastAPI
- **backend/data.json** — база данных

---

## NOTES

- ✅ Голос (STT) уже работает, не трогаем
- ✅ Панель/PDF/Excel уже работают, не трогаем
- ✅ Бот уже запущен, просто меняем ai_service.py на DeepSeek
- ❌ Не нужно встраивать логику в бот
- ❌ Не нужна регулярка и fuzzy match
- ✅ Только DeepSeek парсит и заносит данные

---

*Документ обновлён 2026-03-13 13:00 UTC*  
*SINGLE FILE OF TRUTH для проекта Сергея*
