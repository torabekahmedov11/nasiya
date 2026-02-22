from datetime import datetime
from sqlalchemy import BigInteger, String, Integer, DateTime, ForeignKey, Boolean, Float
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class Tariff(Base):
    __tablename__ = 'tariffs'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True) # trial, standard, premium
    price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sms_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    staff_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    
    stores = relationship("Store", back_populates="tariff")

class Store(Base):
    __tablename__ = 'stores'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False) # Telegram ID of the owner
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    unique_id: Mapped[str] = mapped_column(String(5), unique=True, nullable=False) # 5-digit ID
    store_name: Mapped[str] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    locale: Mapped[str] = mapped_column(String(5), default="uz_lat") # uz_lat or uz_cyr
    
    # Subscription fields
    tariff_id: Mapped[int] = mapped_column(Integer, ForeignKey('tariffs.id'), nullable=True)
    subscription_end_date: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    sms_used_this_month: Mapped[int] = mapped_column(Integer, default=0)

    tariff = relationship("Tariff", back_populates="stores")
    staffs = relationship("Staff", back_populates="store", cascade="all, delete")
    debts = relationship("Debt", back_populates="store", cascade="all, delete")
    logs = relationship("ActionLog", back_populates="store", cascade="all, delete")

class Staff(Base):
    __tablename__ = 'staff'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_id: Mapped[int] = mapped_column(Integer, ForeignKey('stores.id', ondelete='CASCADE'), nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=True) # Telegram ID when registered
    temp_pin: Mapped[str] = mapped_column(String(4), unique=True, nullable=False) # 4-digit PIN
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    
    store = relationship("Store", back_populates="staffs")

class Debt(Base):
    __tablename__ = 'debts'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_id: Mapped[int] = mapped_column(Integer, ForeignKey('stores.id', ondelete='CASCADE'), nullable=False)
    client_name: Mapped[str] = mapped_column(String(255), nullable=False)
    client_phone: Mapped[str] = mapped_column(String(20), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    deadline: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active") # active, paid
    
    store = relationship("Store", back_populates="debts")
    payments = relationship("Payment", back_populates="debt", cascade="all, delete")

class Payment(Base):
    __tablename__ = 'payments'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    debt_id: Mapped[int] = mapped_column(Integer, ForeignKey('debts.id', ondelete='CASCADE'), nullable=False)
    amount_paid: Mapped[float] = mapped_column(Float, nullable=False)
    paid_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    debt = relationship("Debt", back_populates="payments")

class ActionLog(Base):
    __tablename__ = 'action_logs'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_id: Mapped[int] = mapped_column(Integer, ForeignKey('stores.id', ondelete='CASCADE'), nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False) # ID of owner or staff
    action_type: Mapped[str] = mapped_column(String(50), nullable=False) # add_debt, pay_debt, etc.
    description: Mapped[str] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    store = relationship("Store", back_populates="logs")
