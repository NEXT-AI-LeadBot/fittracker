# Как подключить Telegram бота к DeepSeek API

## Готовое решение (уже в боте)

В проекте уже есть рабочий код:

```python
# bot_ai/handlers/messages.py - простой чат с DeepSeek

import httpx
from config import DEEPSEEK_API_KEY

async def chat_with_deepseek(text: str) -> str:
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.deepseek.com/chat/completions",
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": "Ты - умный помощник."},
                    {"role": "user", "content": text}
                ],
                "max_tokens": 500,
            }
        )
    
    data = response.json()
    return data["choices"][0]["message"]["content"]
```

## Конфиг (.env)

```
DEEPSEEK_API_KEY=sk-82bec24556bc491db0c3e126c93d38b7
```

## Тест API

```bash
curl https://api.deepseek.com/chat/completions \
  -H "Authorization: Bearer sk-82bec24556bc491db0c3e126c93d38b7" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-chat","messages":[{"role":"user","content":"Привет"}],"max_tokens":50}'
```

## Статус

✅ Бот уже подключен к DeepSeek!
✅ Ключ работает (баланс $4.99)

Бот отвечает на сообщения в @RA_AI_TRAINER_BOT
