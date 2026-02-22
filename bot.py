import logging
import telebot
from telebot.custom_filters import StateFilter
from telebot.storage import StateMemoryStorage

from config import BOT_TOKEN
from database.database import init_db

# Handlers
from handlers import auth, debts, reports, admin, subscription

logging.basicConfig(level=logging.INFO)

state_storage = StateMemoryStorage()
bot = telebot.TeleBot(BOT_TOKEN, state_storage=state_storage, parse_mode="HTML")

# Register handlers
auth.register_handlers(bot)
debts.register_handlers(bot)
reports.register_handlers(bot)
admin.register_handlers(bot)
subscription.register_handlers(bot)

bot.add_custom_filter(StateFilter(bot))

if __name__ == "__main__":
    init_db()
    
    # Start Scheduler
    from services.scheduler import setup_scheduler
    scheduler = setup_scheduler()
    scheduler.start()
    
    logging.info("Starting bot...")
    bot.infinity_polling()
