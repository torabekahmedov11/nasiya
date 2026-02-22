from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config import DB_URL
from database.models import Base

# Force sqlite instead of aiosqlite if DB_URL contains it
sync_db_url = DB_URL.replace("sqlite+aiosqlite", "sqlite")
engine = create_engine(sync_db_url, echo=False)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_session():
    with SessionLocal() as session:
        yield session
