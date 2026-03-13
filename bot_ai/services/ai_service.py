"""
Единый AI adapter для бота:
- парсинг сообщений тренера в структуру
- советы по питанию/тренировкам
- задел под разные AI backend
"""
import json
import os

import httpx

from config import (
    AI_MODEL,
    AI_PROVIDER,
    ANTHROPIC_KEY,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_BASE_URL,
    OPENAI_KEY,
    OPENAI_MODEL,
)

PARSE_TEMPLATE = """Ты личный ассистент фитнес-тренера.

Сегодня: {today}

Список клиентов тренера:
{clients_str}

Определи, что хочет тренер:
- сохранить замеры
- сохранить тренировку
- сохранить питание
- получить совет
- запросить отчет
- уточнение / неясно

Верни ТОЛЬКО JSON без markdown.

Структура:
{{
  "mode": "save" | "advice" | "report" | "unclear",
  "action": "measures" | "workout" | "nutrition" | "advice" | "report" | "unclear",
  "client_id": "id клиента из списка или null",
  "client_name": "имя как понял из текста",
  "confidence": "high" | "low",
  "clarify": "вопрос для уточнения если не хватает данных",
  "report_type": "pdf" | "excel" | null,
  "question": "суть вопроса тренера для режима advice или ''",
  "data": {{
    "date": "YYYY-MM-DD",
    "weight": число или null,
    "fat": число или null,
    "chest": число или null,
    "waist": число или null,
    "hips": число или null,
    "armR": число или null,
    "armL": число или null,
    "thighR": число или null,
    "thighL": число или null,
    "calf": число или null,
    "notes": "",
    "type": "Силовая" | "Кардио" | "Функциональная" | "Растяжка" | null,
    "duration": число или null,
    "hr": число или null,
    "feel": "5⭐" | "4⭐" | "3⭐" | "2⭐" | "1⭐" | null,
    "exercises": [
      {{
        "name": "название упражнения",
        "muscle": "группа мышц",
        "sets": число или null,
        "reps": число или null,
        "weight": число или null,
        "prevWeight": число или null
      }}
    ],
    "calFact": число или null,
    "calNorm": число или null,
    "prot": число или null,
    "fat_macro": число или null,
    "carb": число или null,
    "water": число или null,
    "correction": "",
    "reason": ""
  }}
}}

Правила:
- основной режим бота: свободная речь тренера
- если тренер просит совет или анализ, это mode=advice
- если тренер просит pdf/excel/отчет, это mode=report
- если в тексте "сегодня", используй дату {today}
- имена клиентов могут быть неточными
- не придумывай отсутствующие значения
- если уверенность низкая, mode=unclear или confidence=low и задай конкретный вопрос
- для питания используй поле fat_macro для макроса жиры, а не fat для процента жира
"""

ADVICE_TEMPLATE = """Ты сильный ассистент фитнес-тренера.

Сегодня: {today}
Клиент:
{client_summary}

Последние замеры:
{measures_summary}

Последние тренировки:
{workouts_summary}

Последнее питание:
{nutrition_summary}

Вопрос тренера:
{question}

Ответь по-русски, коротко и по делу.
Если данных мало, так и скажи и задай 1 уточняющий вопрос.
Не выдумывай факты. Давай практические рекомендации по тренировкам, прогрессии нагрузки, питанию и наблюдению за клиентом.
"""


def _extract_text_from_anthropic(payload: dict) -> str:
    content = payload.get("content", [])
    if not content:
        raise RuntimeError("Anthropic вернул пустой ответ")
    return str(content[0]["text"]).strip()


def _extract_text_from_openai(payload: dict) -> str:
    choices = payload.get("choices", [])
    if not choices:
        raise RuntimeError("OpenAI-compatible backend вернул пустой ответ")
    return str(choices[0]["message"]["content"]).strip()


def _extract_text_from_gemini(payload: dict) -> str:
    candidates = payload.get("candidates", [])
    if not candidates:
        raise RuntimeError("Gemini вернул пустой ответ")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = ''.join(str(part.get('text', '')) for part in parts).strip()
    if not text:
        raise RuntimeError("Gemini вернул ответ без текста")
    return text


def _raise_with_detail(prefix: str, response: httpx.Response) -> None:
    try:
        payload = response.json()
        detail = payload.get('error', {}).get('message') or response.text
    except Exception:
        detail = response.text
    detail = str(detail).strip().replace('\n', ' ')
    raise RuntimeError(f"{prefix}: {detail[:500]}")


async def _chat_text(system: str, user: str, max_tokens: int = 1500) -> str:
    if AI_PROVIDER == "minimax":
        # MiniMax API support (works with or without GroupId)
        minimax_key = os.getenv("MINIMAX_API_KEY", "")
        minimax_group_id = os.getenv("MINIMAX_GROUP_ID", "")
        if not minimax_key:
            raise ValueError("MINIMAX_API_KEY required for MiniMax provider")
        
        # Build URL - GroupId is optional
        url = "https://api.minimaxi.com/v1/text/chatcompletion"
        if minimax_group_id:
            url += f"?GroupId={minimax_group_id}"
        
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                url,
                headers={
                    "Authorization": f"Bearer {minimax_key}",
                    "content-type": "application/json",
                },
                json={
                    "model": OPENAI_MODEL or "kimi-2.5",
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "max_tokens": max_tokens,
                    "temperature": 0.2,
                },
            )
        if response.status_code >= 400:
            _raise_with_detail('MiniMax API error', response)
        return _extract_text_from_openai(response.json())
    
    if AI_PROVIDER == "anthropic":
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": ANTHROPIC_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": AI_MODEL,
                    "max_tokens": max_tokens,
                    "system": system,
                    "messages": [{"role": "user", "content": user}],
                },
            )
        if response.status_code >= 400:
            _raise_with_detail('Anthropic API error', response)
        return _extract_text_from_anthropic(response.json())

    if AI_PROVIDER == "gemini":
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
                params={"key": GEMINI_API_KEY},
                headers={"content-type": "application/json"},
                json={
                    "system_instruction": {
                        "parts": [{"text": system}],
                    },
                    "contents": [
                        {
                            "role": "user",
                            "parts": [{"text": user}],
                        }
                    ],
                    "generationConfig": {
                        "temperature": 0.2,
                        "maxOutputTokens": max_tokens,
                        "responseMimeType": "text/plain",
                    },
                },
            )
        if response.status_code >= 400:
            _raise_with_detail('Gemini API error', response)
        return _extract_text_from_gemini(response.json())

    if AI_PROVIDER == "deepseek":
        # DeepSeek API support
        deepseek_key = os.getenv("DEEPSEEK_API_KEY", "")
        if not deepseek_key:
            raise ValueError("DEEPSEEK_API_KEY required for DeepSeek provider")
        
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                "https://api.deepseek.com/chat/completions",
                headers={
                    "Authorization": f"Bearer {deepseek_key}",
                    "content-type": "application/json",
                },
                json={
                    "model": OPENAI_MODEL or "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "max_tokens": max_tokens,
                    "temperature": 0.2,
                },
            )
        if response.status_code >= 400:
            _raise_with_detail('DeepSeek API error', response)
        return _extract_text_from_openai(response.json())

    if AI_PROVIDER == "qwen":
        # Qwen (Alibaba DashScope) API support
        qwen_key = os.getenv("QWEN_API_KEY", "")
        if not qwen_key:
            raise ValueError("QWEN_API_KEY required for Qwen provider")
        
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
                headers={
                    "Authorization": f"Bearer {qwen_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": OPENAI_MODEL or "qwen-plus",
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "parameters": {
                        "max_tokens": max_tokens,
                        "temperature": 0.2,
                    },
                },
            )
        if response.status_code >= 400:
            _raise_with_detail('Qwen API error', response)
        data = response.json()
        if "output" in data and "text" in data["output"]:
            return data["output"]["text"]
        return _extract_text_from_openai(data)

    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(
            f"{OPENAI_BASE_URL.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENAI_KEY}",
                "content-type": "application/json",
            },
            json={
                "model": OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "max_tokens": max_tokens,
                "temperature": 0.2,
            },
        )
    if response.status_code >= 400:
        _raise_with_detail('OpenAI-compatible API error', response)
    return _extract_text_from_openai(response.json())


def _clients_to_text(clients: list[dict]) -> str:
    return "\n".join(
        f"- {c['fname']} {c['lname']} (id: {c['id']})" for c in clients
    )


def _clean_json_text(raw: str) -> str:
    return raw.replace("```json", "").replace("```", "").strip()


def _normalize_payload(payload: dict) -> dict:
    payload.setdefault("mode", "unclear")
    payload.setdefault("action", "unclear")
    payload.setdefault("client_id", None)
    payload.setdefault("client_name", "")
    payload.setdefault("confidence", "low")
    payload.setdefault("clarify", "Уточните, что именно нужно сделать.")
    payload.setdefault("report_type", None)
    payload.setdefault("question", "")
    data = payload.setdefault("data", {})
    if "fat_macro" in data and "fat" not in data:
        data["fat"] = data.get("fat_macro")
    return payload


async def parse_trainer_message(text: str, clients: list, today: str) -> dict:
    system = PARSE_TEMPLATE.format(today=today, clients_str=_clients_to_text(clients))
    raw = await _chat_text(system, text)
    return _normalize_payload(json.loads(_clean_json_text(raw)))


def _summarize_client(client: dict | None) -> str:
    if not client:
        return "Нет данных клиента"
    return json.dumps(client, ensure_ascii=False, indent=2)


def _summarize_rows(rows: list[dict]) -> str:
    if not rows:
        return "Нет данных"
    return json.dumps(rows, ensure_ascii=False, indent=2)


async def answer_trainer_question(
    question: str,
    today: str,
    client: dict | None,
    last_measures: dict | None,
    workouts: list[dict],
    nutrition: list[dict],
) -> str:
    system = ADVICE_TEMPLATE.format(
        today=today,
        client_summary=_summarize_client(client),
        measures_summary=_summarize_rows([last_measures] if last_measures else []),
        workouts_summary=_summarize_rows(workouts),
        nutrition_summary=_summarize_rows(nutrition),
        question=question,
    )
    return await _chat_text(system, question, max_tokens=1200)
