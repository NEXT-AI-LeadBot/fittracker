"""
Обработчики входящих сообщений:
- голосовые -> Whisper -> process_text
- текст -> process_text
- кнопки подтверждения / отмены
"""
import os
from datetime import date

from aiogram import F, Bot, Router
from aiogram.types import BufferedInputFile, Message

from config import REPORT_BASE_URL, TRAINER_IDS, TRAINER_LOGIN
from db import (
    get_client_by_id,
    get_clients,
    ensure_client_telegram,
    save_reminder,
    get_client_telegram_id,
    get_last_measures,
    get_recent_nutrition,
    get_recent_workouts,
    get_trainer_id_from_db,
    save_measures,
    save_nutrition,
    save_workout,
)
from services.deepseek_service import answer_trainer_question, parse_trainer_message
from services import fetch_report_file, transcribe_voice
from utils import (
    confirm_kb,
    default_kb,
    format_measures_confirm,
    format_nutrition_confirm,
    format_workout_confirm,
)

router = Router()

pending: dict = {}


# ПАРСЕР - извлекает данные из сообщения тренера
@router.message(F.text)
async def parse_trainer_data(msg: Message):
    """Парсит данные из сообщения тренера и сохраняет в базу"""
    text = msg.text.strip()
    
    # Игнорируем команды
    if text.startswith("/"):
        return
    
    await msg.answer("📝 Парсирую данные...")
    
    try:
        import httpx
        from config import DEEPSEEK_API_KEY
        
        # Получить список клиентов
        from db import get_clients
        clients = get_clients(trainer_db_id=1)
        clients_str = "\n".join([f"- {c['fname']} {c['lname']} (ID: {c['id']})" for c in clients])
        
        system_prompt = f"""Ты ассистент фитнес-тренера.

Твоя задача: извлечь из сообщения тренера данные о клиенте и вернуть ТОЛЬКО JSON.

Список клиентов:
{clients_str}

Сообщение тренера:
{text}

Верни ТОЛЬКО такой JSON (без текста, без markdown):

{{
  "action": "measures" | "workout" | "nutrition" | "reminder" | "unclear",
  "client_id": "ID клиента или null",
  "client_name": "имя клиента",
  "data": {{
    "weight": число или null,
    "height": число или null,
    "waist": число или null,
    "hips": число или null,
    "exercise": "название упражнения или null",
    "sets": число или null,
    "reps": число или null,
    "weight_lifted": число или null,
    "notes": "заметки"
  }},
  "clarify": "вопрос если не понял или null",
  "remind_at": "YYYY-MM-DD HH:MM:SS или null",
  "reminder_text": "текст напоминания или null"
}}

Правила:
- Найди клиента по имени в списке
- Если "напомни", "напомнить" кому-то когда-то - это action=reminder: укажи client_id, remind_at (YYYY-MM-DD HH:MM:00), reminder_text
- Если упоминает "вес", "замер", "параметры" - это measures
- Если упоминает "упражнение", "подходы", "повторения" - это workout
- Если непонятно - спроси уточнение
- НЕ болтай, НЕ объясняй - только JSON"""
        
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
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": text}
                    ],
                    "max_tokens": 500,
                }
            )
        
        if response.status_code == 200:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # Извлечь JSON из ответа
            import json
            import re
            json_match = re.search(r'\{[^{}]*\}', content, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group())
                
                if parsed.get("action") == "unclear" or not parsed.get("client_id"):
                    clarify = parsed.get("clarify", "Не понял. Укажите имя клиента и что нужно сохранить.")
                    await msg.answer(f"❓ {clarify}")
                    return
                
                # Сохранить в базу
                from db import save_measures, save_workout, save_nutrition
                action = parsed.get("action")
                client_id = parsed.get("client_id")
                data = parsed.get("data", {})
                
                if action == "measures":
                    save_measures(trainer_id=1, client_id=client_id, data=data)
                elif action == "workout":
                    save_workout(trainer_id=1, client_id=client_id, data=data)
                elif action == "nutrition":
                    save_nutrition(trainer_id=1, client_id=client_id, data=data)
                elif action == "reminder":
                    r_at = (parsed.get("remind_at") or "").strip()
                    r_text = (parsed.get("reminder_text") or parsed.get("text") or "Напоминание").strip()
                    if not r_at:
                        await msg.answer("❓ Укажите дату и время напоминания.")
                        return
                    save_reminder(client_id=client_id, trainer_id=1, remind_at=r_at, text=r_text)
                    await msg.answer(f"✅ Напоминание создано для {parsed.get('client_name')}: {r_text} в {r_at}")
                    return
                
                await msg.answer(f"✅ Сохранено! {action} для клиента {parsed.get('client_name')}")
            else:
                await msg.answer(f"❓ Не понял формат. Пример: 'Анна, вес 65кг'")
        else:
            await msg.answer(f"❌ Ошибка API: {response.status_code}")
    except Exception as e:
        await msg.answer(f"❌ Ошибка: {e}")


@router.message(F.text == "✅ Сохранить")
async def confirm_save(msg: Message):
    uid = msg.from_user.id
    if uid not in pending:
        await msg.answer("Нечего сохранять. Отправьте данные.")
        return

    p = pending.pop(uid)
    parsed = p["parsed"]
    tid = p["trainer_db_id"]
    action = parsed["action"]
    client_id = parsed["client_id"]
    data = parsed["data"]

    try:
        if action == "measures":
            save_measures(tid, client_id, data)
        elif action == "workout":
            save_workout(tid, client_id, data)
        elif action == "nutrition":
            save_nutrition(tid, client_id, data)

        await msg.answer(
            "✅ <b>Сохранено!</b> Данные появятся в приложении.",
            parse_mode="HTML",
            reply_markup=default_kb(),
        )
    except Exception as e:
        await msg.answer(f"❌ Ошибка сохранения: {e}")


@router.message(F.text == "❌ Отмена")
async def cancel_save(msg: Message):
    pending.pop(msg.from_user.id, None)
    await msg.answer("Отменено.", reply_markup=default_kb())


@router.message(F.text == "✏️ Исправить")
async def edit_data(msg: Message):
    await msg.answer(
        "Напишите исправленную версию и я разберу заново.",
        reply_markup=default_kb(),
    )


async def _handle_report_request(msg: Message, parsed: dict, clients: list[dict]):
    client_id = parsed.get("client_id")
    report_type = parsed.get("report_type") or "pdf"
    if not client_id:
        clarify = parsed.get("clarify", "Уточните клиента для отчета.")
        await msg.answer(f"❓ {clarify}".replace("Думаю, ", "").replace("Думаю ", ""))
        return

    client = next((c for c in clients if c["id"] == client_id), None)
    client_name = f"{client['fname']} {client['lname']}" if client else parsed.get("client_name", "клиент")

    if not REPORT_BASE_URL:
        await msg.answer(
            f"📄 Запрос на {report_type.upper()} для {client_name} распознан.\n"
            "Нужно настроить REPORT_BASE_URL, чтобы бот сам присылал файл."
        )
        return

    try:
        content, filename, content_type = await fetch_report_file(report_type, client_id)
        await msg.answer_document(
            BufferedInputFile(content, filename=filename),
            caption=f"{report_type.upper()} — {client_name}",
        )
    except Exception as e:
        await msg.answer(f"❌ Не удалось получить {report_type.upper()}: {e}")


async def _handle_advice_request(msg: Message, parsed: dict, today: str):
    client_id = parsed.get("client_id")
    answer = await answer_trainer_question(
        question=parsed.get("question") or msg.text,
        today=today,
        client=get_client_by_id(client_id) if client_id else None,
        last_measures=get_last_measures(client_id) if client_id else None,
        workouts=get_recent_workouts(client_id) if client_id else [],
        nutrition=get_recent_nutrition(client_id) if client_id else [],
    )
    await msg.answer(answer, reply_markup=default_kb())


async def process_text(msg: Message, text: str):
    uid = msg.from_user.id
    if TRAINER_IDS and uid not in TRAINER_IDS:
        try:
            ensure_client_telegram(uid, trainer_id=1)
        except Exception:
            pass
        await msg.answer("Записан. Ожидайте напоминаний от тренера.")
        return

    # ВРЕМЕННО: пропускаем проверку базы для теста
    # tid = get_trainer_id_from_db(TRAINER_LOGIN)
    tid = 1  # Тестовый ID
    clients = [{"id": "1", "fname": "Тест", "lname": "Клиент"}]  # Тестовые клиенты
    
    await msg.answer("⏳ Разбираю...")

    try:
        today = date.today().isoformat()
        parsed = await parse_trainer_message(text, clients, today)
    except Exception as e:
        await msg.answer(f"❌ Ошибка AI-разбора: {e}")
        return

    mode = parsed.get("mode", "unclear")
    action = parsed.get("action")
    confidence = parsed.get("confidence", "high")

    if mode == "report":
        await _handle_report_request(msg, parsed, clients)
        return

    if mode == "advice":
        await _handle_advice_request(msg, parsed, today)
        return

    if mode == "unclear" or action == "unclear" or confidence == "low":
        clarify = parsed.get("clarify", "Уточните пожалуйста.")
        await msg.answer(f"❓ {clarify}".replace("Думаю, ", "").replace("Думаю ", ""))
        return

    if not parsed.get("client_id"):
        names = "\n".join([f"• {c['fname']} {c['lname']}" for c in clients])
        await msg.answer(
            f"❓ Не могу определить клиента из: <i>{parsed.get('client_name', '?')}</i>\n\n"
            f"Ваши клиенты:\n{names}\n\nПовторите с точным именем.",
            parse_mode="HTML",
        )
        return

    client = next((c for c in clients if c["id"] == parsed["client_id"]), None)
    client_name = f"{client['fname']} {client['lname']}" if client else parsed.get("client_name", "?")
    data = parsed.get("data", {})
    if "fat_macro" in data and "fat" not in data:
        data["fat"] = data.get("fat_macro")

    if action == "measures":
        preview = format_measures_confirm(data, client_name)
    elif action == "workout":
        preview = format_workout_confirm(data, client_name)
    elif action == "nutrition":
        preview = format_nutrition_confirm(data, client_name)
    else:
        await msg.answer("❓ Не понял тип данных. Попробуйте ещё раз.")
        return

    pending[uid] = {"parsed": parsed, "trainer_db_id": tid}
    await msg.answer(
        f"{preview}\n\n<b>Сохранить эти данные?</b>",
        parse_mode="HTML",
        reply_markup=confirm_kb(),
    )


@router.message(F.voice)
async def handle_voice(msg: Message, bot: Bot):
    processing = await msg.answer("🎙 Распознаю голос...")
    file = await bot.get_file(msg.voice.file_id)
    path = f"/tmp/voice_{msg.from_user.id}.ogg"
    await bot.download_file(file.file_path, path)
    text = await transcribe_voice(path)
    os.remove(path)
    if not text:
        await processing.delete()
        await msg.answer("❌ Не удалось распознать голос. Попробуйте текстом.")
        return
    await processing.edit_text(f"🎙 Распознано: <i>{text}</i>", parse_mode="HTML")
    await process_text(msg, text)


@router.message(F.text)
async def handle_text(msg: Message):
    if msg.text.startswith("/"):
        return
    await process_text(msg, msg.text)

