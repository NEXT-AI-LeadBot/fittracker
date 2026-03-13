"""
Сервис распознавания голосовых сообщений через OpenAI Whisper
"""
import httpx

from config import OPENAI_KEY


async def transcribe_voice(file_path: str) -> str:
    if not OPENAI_KEY:
        return "[голосовые сообщения требуют OPENAI_KEY для Whisper]"

    async with httpx.AsyncClient(timeout=30) as client:
        with open(file_path, "rb") as f:
            r = await client.post(
                "https://api.openai.com/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {OPENAI_KEY}"},
                files={"file": ("voice.ogg", f, "audio/ogg")},
                data={"model": "whisper-1", "language": "ru"},
            )
    return r.json().get("text", "")
