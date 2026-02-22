import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "7652021085:AAFSPXamP60hD7BWPnByeS90qNujr6wgNtk")

# For local testing, we'll use SQLite instead of PostgreSQL for now
DB_URL = os.getenv("DB_URL", "sqlite+aiosqlite:///nasiyabot.db")

# We can replace this when Eskiz API key is provided
ESKIZ_EMAIL = os.getenv("ESKIZ_EMAIL", "")
ESKIZ_PASSWORD = os.getenv("ESKIZ_PASSWORD", "")
