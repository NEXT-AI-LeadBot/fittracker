"""
FitTracker PRO — Telegram Bot (Webhook Mode via aiohttp)
"""
import asyncio
import os
from aiohttp import web

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Update

from config import BOT_TOKEN, TRAINER_IDS
from handlers.commands import router as commands_router
from handlers.messages import router as messages_router

# Bot setup
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

dp.include_router(commands_router)
dp.include_router(messages_router)

# Webhook settings
WEBHOOK_SECRET = "fittracker_secret_change_me"
WEBHOOK_PATH = "/telegram-webhook"
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "https://raaipro.com") + WEBHOOK_PATH

# Internal server
INTERNAL_PORT = 3001


async def on_startup(dispatcher: Dispatcher):
    """Set webhook on startup"""
    await bot.set_webhook(WEBHOOK_URL, secret_token=WEBHOOK_SECRET)
    print(f"🤖 Webhook установлен: {WEBHOOK_URL}")


async def on_shutdown(dispatcher: Dispatcher):
    """Remove webhook on shutdown"""
    await bot.delete_webhook()
    await bot.session.close()
    print("🛑 Webhook удалён")


async def handle_webhook(request):
    """Handle incoming Telegram updates"""
    try:
        # Get secret token from header
        secret = request.headers.get('X-Telegram-Bot-Api-Secret-Token')
        if secret != WEBHOOK_SECRET:
            return web.Response(status=403, text='Forbidden')
        
        # Get update from request
        update = Update.model_validate(await request.json())
        
        # Process update through dispatcher
        await dp.process_update(update)
        
        return web.Response_ok()
    except Exception as e:
        print(f"Error processing update: {e}")
        return web.Response(status=500, text='Internal Server Error')


async def main():
    """Start webhook server"""
    app = web.Application()
    
    # Add webhook handler
    app.router.add_post(WEBHOOK_PATH, handle_webhook)
    
    # Startup/shutdown handlers
    app.on_startup.append(lambda app: on_startup(dp))
    app.on_shutdown.append(lambda app: on_shutdown(dp))
    
    print(f"🚀 Запуск webhook сервера на порту {INTERNAL_PORT}...")
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '127.0.0.1', INTERNAL_PORT)
    await site.start()
    
    # Keep running
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
