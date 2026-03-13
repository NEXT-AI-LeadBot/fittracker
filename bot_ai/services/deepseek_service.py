"""
DeepSeek AI Service — парсинг и обработка сообщений тренера
Подключение к DeepSeek API для интерпретации текста/голоса
"""
import json
import os
from datetime import date

import httpx

from config import DEEPSEEK_API_KEY

DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"

# Промпт для парсинга сообщений тренера
PARSE_PROMPT = """Ты AI-ассистент личного тренера Сергея.

Твоя задача: парсить сообщение тренера и вернуть структурированные данные.

Сегодня: {today}

Список клиентов:
{clients_str}

Сообщение тренера:
{user_message}

Вернись ТОЛЬКО JSON (без markdown, без комментариев):

{{
  "mode": "save" | "advice" | "report" | "unclear",
  "action": "workout" | "measures" | "nutrition" | "report" | "advice" | "unclear",
  "client_id": "ID клиента или null",
  "client_name": "имя клиента",
  "confidence": "high" | "low",
  "data": {{
    "date": "YYYY-MM-DD",
    "exercise": "название упражнения или null",
    "weight": число или null,
    "reps": число или null,
    "sets": число или null,
    "notes": "дополнительные заметки"
  }},
  "clarify": "вопрос для уточнения если нужно или null"
}}

Правила:
- Если тренер упоминает имя клиента, найди его в списке
- Если спрашивает про PDF/Excel, это mode=report
- Если просит совет, это mode=advice
- Если сохраняет данные, это mode=save
- Не выдумывай значения, оставляй null если не ясно
- Уверенность high если всё ясно, low если нужны уточнения
"""


async def parse_message(
    text: str,
    clients: list,
) -> dict:
    """
    Отправить сообщение в DeepSeek, получить парсированные данные.
    
    Args:
        text: Сообщение тренера
        clients: Список клиентов [{id, fname, lname}, ...]
    
    Returns:
        {
            "mode": "save|advice|report|unclear",
            "action": "workout|measures|nutrition|report|advice|unclear",
            "client_id": "id или null",
            "client_name": "имя",
            "confidence": "high|low",
            "data": {...},
            "clarify": "вопрос или null"
        }
    """
    if not DEEPSEEK_API_KEY:
        raise RuntimeError("DEEPSEEK_API_KEY не установлен в .env")
    
    # Форматировать список клиентов
    clients_str = "\n".join(
        [f"- {c['fname']} {c['lname']} (ID: {c['id']})" for c in clients]
    )
    
    today = date.today().isoformat()
    
    prompt = PARSE_PROMPT.format(
        today=today,
        clients_str=clients_str,
        user_message=text
    )
    
    # Отправить в DeepSeek
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{DEEPSEEK_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": DEEPSEEK_MODEL,
                    "messages": [
                        {
                            "role": "system",
                            "content": "Ты JSON-парсер. Вернись ТОЛЬКО валидным JSON."
                        },
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2,
                    "max_tokens": 1000,
                }
            )
        
        if response.status_code != 200:
            raise RuntimeError(
                f"DeepSeek API error {response.status_code}: {response.text}"
            )
        
        # Парсить ответ
        data = response.json()
        assistant_message = data["choices"][0]["message"]["content"]
        
        # Извлечь JSON из ответа
        try:
            result = json.loads(assistant_message)
        except json.JSONDecodeError:
            # Попробовать найти JSON в тексте
            import re
            json_match = re.search(r'\{.*\}', assistant_message, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                raise RuntimeError(f"Не могу парсить JSON: {assistant_message}")
        
        return result
    
    except httpx.TimeoutException:
        raise RuntimeError("DeepSeek API timeout (30s)")
    except Exception as e:
        raise RuntimeError(f"DeepSeek API error: {str(e)}")


async def get_advice(
    question: str,
    client: dict = None,
    last_measures: list = None,
    workouts: list = None,
) -> str:
    """
    Получить совет от AI по вопросу тренера.
    
    Args:
        question: Вопрос тренера
        client: Данные клиента (опционально)
        last_measures: Последние замеры (опционально)
        workouts: Последние тренировки (опционально)
    
    Returns:
        Текст совета
    """
    if not DEEPSEEK_API_KEY:
        raise RuntimeError("DEEPSEEK_API_KEY не установлен в .env")
    
    client_info = ""
    if client:
        client_info = f"Клиент: {client.get('fname')} {client.get('lname')}\n"
    
    measures_info = ""
    if last_measures:
        measures_info = f"Последние замеры: {last_measures}\n"
    
    workouts_info = ""
    if workouts:
        workouts_info = f"Последние тренировки: {workouts}\n"
    
    prompt = f"""Ты AI-ассистент фитнес-тренера.

{client_info}{measures_info}{workouts_info}

Вопрос тренера: {question}

Ответь по-русски, коротко и по делу. Дай практические рекомендации.
Если данных мало, скажи об этом и задай 1 уточняющий вопрос.
"""
    
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{DEEPSEEK_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": DEEPSEEK_MODEL,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.5,
                    "max_tokens": 1500,
                }
            )
        
        if response.status_code != 200:
            raise RuntimeError(f"DeepSeek API error {response.status_code}")
        
        data = response.json()
        return data["choices"][0]["message"]["content"]
    
    except Exception as e:
        raise RuntimeError(f"DeepSeek advice error: {str(e)}")


# Для совместимости с существующим кодом
async def parse_trainer_message(text: str, clients: list, today: str = None) -> dict:
    """Совместимая функция для замены ai_service.parse_trainer_message"""
    return await parse_message(text, clients)


async def answer_trainer_question(
    question: str,
    today: str = None,
    client: dict = None,
    last_measures: list = None,
    workouts: list = None,
    nutrition: list = None,
) -> str:
    """Совместимая функция для замены ai_service.answer_trainer_question"""
    return await get_advice(question, client, last_measures, workouts)
