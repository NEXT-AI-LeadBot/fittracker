"""
Обработчики команд: /start, /clients
"""
from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from config import TRAINER_IDS, TRAINER_LOGIN
from db import get_clients, get_trainer_id_from_db

router = Router()


@router.message(CommandStart())
async def cmd_start(msg: Message):
    if TRAINER_IDS and msg.from_user.id not in TRAINER_IDS:
        await msg.answer("❌ У вас нет доступа к этому боту.")
        return
    await msg.answer(
        "👋 *FitTracker PRO Bot*\n\n"
        "Диктуйте или пишите данные клиентов — я разберу и занесу в систему.\n"
        "Также можно спрашивать совета по тренировкам и питанию.\n\n"
        "*Примеры записи:*\n"
        "• _Анна сегодня 67.5 кг, талия 71 см, бёдра 94_\n"
        "• _Дима жим лёжа 5×8 на 95, становая 4×6 на 120 кг_\n"
        "• _Аня питание 1680 ккал, белки 140, снизить углеводы на 20г — вес встал_\n\n"
        "*Примеры вопросов:*\n"
        "• _Что скорректировать по питанию у Анны, если вес встал?_\n"
        "• _Пора ли Диме повышать рабочий вес?_\n\n"
        "Также принимаю голосовые сообщения 🎙",
        parse_mode="Markdown",
    )


@router.message(Command("clients"))
async def cmd_clients(msg: Message):
    if TRAINER_IDS and msg.from_user.id not in TRAINER_IDS:
        return
    tid = get_trainer_id_from_db(TRAINER_LOGIN)
    if not tid:
        await msg.answer("❌ Тренер не найден в БД")
        return
    clients = get_clients(tid)
    if not clients:
        await msg.answer("Клиентов пока нет. Добавьте через приложение.")
        return
    lines = ["*Ваши клиенты:*"]
    for c in clients:
        lines.append(f"• {c['fname']} {c['lname']}")
    await msg.answer("\n".join(lines), parse_mode="Markdown")
