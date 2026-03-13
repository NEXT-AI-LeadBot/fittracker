"""
Сервис разбора сообщений тренера через Claude API
"""
import json
from datetime import date

import httpx

from config import ANTHROPIC_KEY

SYSTEM_TEMPLATE = """Ты помощник персонального тренера. Разбираешь его сообщения и извлекаешь данные для занесения в систему.

Сегодня: {today}

Список клиентов тренера:
{clients_str}

Твоя задача — вернуть ТОЛЬКО JSON объект без пояснений и markdown.

Структура JSON:
{{
  "action": "measures" | "workout" | "nutrition" | "unclear",
  "client_id": "id клиента из списка или null",
  "client_name": "имя как понял из текста",
  "confidence": "high" | "low",
  "clarify": "вопрос для уточнения если confidence=low или action=unclear",
  "data": {{
    // Для measures:
    "date": "YYYY-MM-DD",
    "weight": число или null,
    "fat": процент жира или null,
    "chest": обхват груди см или null,
    "waist": талия см или null,
    "hips": бёдра см или null,
    "armR": плечо правое или null,
    "armL": плечо левое или null,
    "thighR": бедро правое или null,
    "thighL": бедро левое или null,
    "calf": голень или null,
    "notes": заметки или "",

    // Для workout:
    "date": "YYYY-MM-DD",
    "type": "Силовая" | "Кардио" | "Функциональная" | "Растяжка",
    "duration": минуты или null,
    "hr": пульс или null,
    "feel": "5⭐" | "4⭐" | "3⭐" | "2⭐" | "1⭐" или null,
    "notes": заметки тренера или "",
    "exercises": [
      {{
        "name": "название упражнения",
        "muscle": "группа мышц",
        "sets": количество подходов,
        "reps": "повторения",
        "weight": рабочий вес кг или null,
        "prevWeight": предыдущий вес если упомянут или null
      }}
    ],

    // Для nutrition:
    "date": "YYYY-MM-DD",
    "calFact": фактические калории или null,
    "calNorm": норма калорий или null,
    "prot": белки г или null,
    "fat": жиры г или null,
    "carb": углеводы г или null,
    "water": вода мл или null,
    "correction": коррекция питания строкой или "",
    "reason": причина коррекции или ""
  }}
}}

Правила:
- Если тренер говорит "сегодня" — используй дату {today}
- Имена клиентов могут быть неточными (Аня = Анна, Дима = Дмитрий)
- Если action=unclear или confidence=low — заполни поле clarify с конкретным вопросом
- Не придумывай данные которых нет в тексте — ставь null
- Веса упражнений всегда числа (не строки)
- ТОЛЬКО JSON, никакого текста вокруг"""


async def parse_with_claude(text: str, clients: list, today: str) -> dict:
    clients_str = "\n".join(
        [f"- {c['fname']} {c['lname']} (id: {c['id']})" for c in clients]
    )
    system = SYSTEM_TEMPLATE.format(today=today, clients_str=clients_str)

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": ANTHROPIC_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 1500,
                "system": system,
                "messages": [{"role": "user", "content": text}],
            },
        )
    raw = r.json()["content"][0]["text"].strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)
