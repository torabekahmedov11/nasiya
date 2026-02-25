import os
import telebot
from flask import Flask, request
from telebot.custom_filters import StateFilter
from telebot.storage import StateMemoryStorage

from config import BOT_TOKEN
from database.database import init_db

# Handlers
from handlers import auth, debts, reports, admin, subscription

# Initialize Database (optional, usually handled once)
init_db()

# State storage - Note: Memory storage will be reset on every request in Serverless!
# For persistence, a Redis-based storage should be used.
# But for now, we follow the current project structure.
state_storage = StateMemoryStorage()
bot = telebot.TeleBot(BOT_TOKEN, state_storage=state_storage, parse_mode="HTML")

# Register handlers
auth.register_handlers(bot)
debts.register_handlers(bot)
reports.register_handlers(bot)
admin.register_handlers(bot)
subscription.register_handlers(bot)

bot.add_custom_filter(StateFilter(bot))

app = Flask(__name__)

@app.route("/", methods=["GET"])
def index():
    return "Nasiya Bot is running!"

@app.route("/webhook", methods=["POST"])
def webhook():
    if request.headers.get("content-type") == "application/json":
        json_string = request.get_data().decode("utf-8")
        update = telebot.types.Update.de_json(json_string)
        bot.process_new_updates([update])
        return "", 200
    else:
        return "Invalid Content-Type", 403

# Vercel entry point
if __name__ == "__main__":
    app.run(debug=True)
