"""
Клавиатуры для бота
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def default_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="/clients"), KeyboardButton(text="/start")]],
        resize_keyboard=True,
    )


def confirm_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[
            KeyboardButton(text="✅ Сохранить"),
            KeyboardButton(text="❌ Отмена"),
            KeyboardButton(text="✏️ Исправить"),
        ]],
        resize_keyboard=True,
    )
