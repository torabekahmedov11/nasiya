import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from config import BOT_TOKEN
from database.database import init_db

# Handlers
from handlers import auth, debts, reports

logging.basicConfig(level=logging.INFO)

async def main():
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    
    # Initialize DB
    await init_db()
    
    # Register routers
    dp.include_router(auth.router)
    dp.include_router(debts.router)
    dp.include_router(reports.router)
    
    # Start Scheduler
    from services.scheduler import setup_scheduler
    scheduler = setup_scheduler()
    scheduler.start()
    
    # Start polling
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
