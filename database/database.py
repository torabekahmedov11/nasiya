from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config import DB_URL
from database.models import Base, Tariff

# Force sqlite instead of aiosqlite if DB_URL contains it
sync_db_url = DB_URL.replace("sqlite+aiosqlite", "sqlite")
engine = create_engine(sync_db_url, echo=False)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

def init_db():
    Base.metadata.create_all(bind=engine)
    
    with SessionLocal() as session:
        if session.query(Tariff).count() == 0:
            tariffs = [
                Tariff(name="trial", price=0.0, sms_limit=10, staff_limit=1),
                Tariff(name="standart", price=9900.0, sms_limit=40, staff_limit=2),
                Tariff(name="premium", price=19900.0, sms_limit=100, staff_limit=5)
            ]
            session.add_all(tariffs)
            session.commit()

def get_session():
    with SessionLocal() as session:
        yield session
