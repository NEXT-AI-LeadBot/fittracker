"""
n8n webhook integration для FitTracker bot

Отправляет данные в n8n для:
1. Обработки через DeepSeek
2. Заноса в Google Sheets
3. Синхронизации с backend/data.json
"""

import os
import httpx
import json
from datetime import datetime
from typing import Optional

# n8n webhook endpoint
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://127.0.0.1:5678/webhook/fittracker-trainer")


async def send_to_n8n(
    user_id: int,
    message_text: str,
    trainer_id: Optional[int] = None,
    timestamp: Optional[str] = None
) -> dict:
    """
    Отправить сообщение тренера в n8n workflow.
    
    n8n обработает:
    1. Парсинг через DeepSeek
    2. Занос в Google Sheets
    3. Синхронизацию с backend/data.json
    
    Args:
        user_id: Telegram user ID
        message_text: Сообщение тренера
        trainer_id: ID тренера (опционально)
        timestamp: ISO timestamp (опционально, по умолчанию now)
    
    Returns:
        dict: Результат от n8n (parsed data или error)
    
    Example:
        result = await send_to_n8n(
            user_id=123456,
            message_text="Иван Петров, жим 20кг 10 раз 3 подхода"
        )
        # result = {
        #   "client_name": "Иван Петров",
        #   "exercise": "жим",
        #   "weight": 20,
        #   "reps": 10,
        #   "sets": 3,
        #   "status": "recorded"
        # }
    """
    
    if not timestamp:
        timestamp = datetime.now().isoformat()
    
    payload = {
        "user_id": user_id,
        "trainer_id": trainer_id,
        "message": message_text,
        "timestamp": timestamp
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                N8N_WEBHOOK_URL,
                json=payload,
                timeout=30.0  # n8n может быть долгим (API calls)
            )
            
            response.raise_for_status()
            result = response.json()
            
            return {
                "success": True,
                "data": result,
                "status": "recorded"
            }
    
    except httpx.TimeoutException:
        return {
            "success": False,
            "error": "n8n timeout (workflow takes too long)",
            "status": "timeout"
        }
    
    except httpx.HTTPError as e:
        return {
            "success": False,
            "error": f"n8n HTTP error: {str(e)}",
            "status": "error"
        }
    
    except json.JSONDecodeError:
        return {
            "success": False,
            "error": "Invalid JSON response from n8n",
            "status": "error"
        }
    
    except Exception as e:
        return {
            "success": False,
            "error": f"Unexpected error: {str(e)}",
            "status": "error"
        }


async def send_to_n8n_async(
    user_id: int,
    message_text: str,
    trainer_id: Optional[int] = None
) -> bool:
    """
    Отправить в n8n БЕЗ ожидания ответа (fire-and-forget).
    
    Полезно чтобы не блокировать Telegram обработчик.
    
    Args:
        user_id: Telegram user ID
        message_text: Сообщение тренера
        trainer_id: ID тренера (опционально)
    
    Returns:
        bool: True если отправлено, False если ошибка
    """
    
    payload = {
        "user_id": user_id,
        "trainer_id": trainer_id,
        "message": message_text,
        "timestamp": datetime.now().isoformat()
    }
    
    try:
        async with httpx.AsyncClient() as client:
            # Отправить без ожидания (fire-and-forget)
            await client.post(
                N8N_WEBHOOK_URL,
                json=payload,
                timeout=5.0
            )
        return True
    except Exception as e:
        print(f"❌ n8n fire-and-forget error: {e}")
        return False


def format_n8n_result(result: dict) -> str:
    """
    Форматировать ответ от n8n для Telegram сообщения.
    
    Args:
        result: Результат от send_to_n8n()
    
    Returns:
        str: Форматированное сообщение для бота
    
    Example:
        result = await send_to_n8n(123, "Иван Петров, жим 20кг")
        message = format_n8n_result(result)
        # "✅ Записано: Иван Петров - жим: 20kg x 10 x 3"
    """
    
    if not result.get("success"):
        error = result.get("error", "Unknown error")
        status = result.get("status", "error")
        
        if status == "timeout":
            return "⏱️ n8n обрабатывает слишком долго. Попробуйте позже."
        else:
            return f"❌ Ошибка обработки: {error}"
    
    data = result.get("data", {})
    
    if isinstance(data, dict):
        # Если n8n вернул распарсённые данные
        client_name = data.get("client_name", "?")
        exercise = data.get("exercise", "?")
        weight = data.get("weight", "?")
        reps = data.get("reps", "?")
        sets = data.get("sets", "?")
        
        return (
            f"✅ Записано:\n"
            f"👤 {client_name}\n"
            f"🏋️ {exercise}: {weight}kg x {reps} x {sets}"
        )
    else:
        # Если n8n вернул просто сообщение
        return f"✅ {str(data)}"
