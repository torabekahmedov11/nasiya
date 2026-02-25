import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "7652021085:AAFSPXamP60hD7BWPnByeS90qNujr6wgNtk")

# For local testing, we'll use SQLite, for production (Vercel) we expect PostgreSQL
DB_URL = os.getenv("DB_URL", "sqlite+aiosqlite:///nasiyabot.db")
if not DB_URL.startswith("sqlite") and DB_URL.startswith("postgres"):
    # Fix for newer SQLAlchemy versions which require postgresql:// instead of postgres://
    DB_URL = DB_URL.replace("postgres://", "postgresql://", 1)

# We can replace this when Eskiz API key is provided
ESKIZ_EMAIL = os.getenv("ESKIZ_EMAIL", "")
ESKIZ_PASSWORD = os.getenv("ESKIZ_PASSWORD", "")
