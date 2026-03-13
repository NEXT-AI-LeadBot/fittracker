"""
FitTracker PRO — Telegram Bot
Точка входа: запуск polling
"""
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, TRAINER_IDS
from db import (
    init_db_schema,
    get_pending_reminders,
    mark_reminder_sent,
    get_client_telegram_id,
)
from handlers.commands import router as commands_router
from handlers.messages import router as messages_router


async def reminder_worker(bot: Bot):
    """Каждые 60 секунд проверяет напоминания и отправляет клиентам."""
    while True:
        try:
            await asyncio.sleep(60)
            for r in get_pending_reminders():
                tid = get_client_telegram_id(r["client_id"])
                if tid:
                    try:
                        await bot.send_message(tid, f"⏰ Напоминание: {r['text']}")
                    except Exception:
                        pass
                mark_reminder_sent(r["id"])
        except asyncio.CancelledError:
            break
        except Exception:
            pass


async def main():
    init_db_schema()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(commands_router)
    dp.include_router(messages_router)

    task_reminder = asyncio.create_task(reminder_worker(bot))
    try:
        print("🤖 FitTracker Bot запущен!")
        print(f"   Тренеры с доступом: {TRAINER_IDS or 'все'}")
        await dp.start_polling(bot)
    finally:
        task_reminder.cancel()
        try:
            await task_reminder
        except asyncio.CancelledError:
            pass


if __name__ == "__main__":
    asyncio.run(main())
