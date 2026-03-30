
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean,DateTime, Enum as SAEnum, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
from models import SubscriptionStatus, BillingCycle
import os

# ─────────────────────────────────────────
#  Setup 
# ─────────────────────────────────────────

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///subscriptions.db")

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

# ─────────────────────────────────────────
# --- Tables 
# ─────────────────────────────────────────

class UserTable(Base):
    __tablename__ = "users"

    user_id        = Column(Integer, primary_key=True, autoincrement=True)
    name           = Column(String, nullable=False)
    email          = Column(String, unique=True, nullable=False)
    password_hash  = Column(String, nullable=False)
    created_at     = Column(DateTime, default=datetime.now)

    subscriptions  = relationship("SubscriptionTable", back_populates="user")


class NetflixPlanTable(Base):
    __tablename__ = "netflix_plans"

    plan_id      = Column(Integer, primary_key=True, autoincrement=True)
    name         = Column(String, nullable=False)          # "Standard", "Premium"
    price        = Column(Float, nullable=False)
    max_screens  = Column(Integer, nullable=False)
    has_4k       = Column(Boolean, default=False)

    subscriptions = relationship("SubscriptionTable", back_populates="plan")


class SubscriptionTable(Base):
    __tablename__ = "subscriptions"

    subscription_id   = Column(Integer, primary_key=True, autoincrement=True)
    user_id           = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    plan_id           = Column(Integer, ForeignKey("netflix_plans.plan_id"), nullable=False)
    billing_cycle     = Column(SAEnum(BillingCycle), nullable=False)
    start_date        = Column(DateTime, default=datetime.now)
    next_billing_date = Column(DateTime, nullable=False)
    status            = Column(SAEnum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE)
    cancelled_at      = Column(DateTime, nullable=True)

    user = relationship("UserTable", back_populates="subscriptions")
    plan = relationship("NetflixPlanTable", back_populates="subscriptions")

# ─────────────────────────────────────────
# --- DB Lifecycle
# ─────────────────────────────────────────

def create_tables():
    """Creates all tables if they don't exist. Call on app startup."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Yields a DB session. Always use with a try/finally or context manager."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_netflix_plans(db):
    """Populates the Netflix plans if the table is empty."""
    if db.query(NetflixPlanTable).count() == 0:
        plans = [
            NetflixPlanTable(name="Standard with Ads", price=8.99,  max_screens=2, has_4k=False),
            NetflixPlanTable(name="Standard",          price=19.49, max_screens=2, has_4k=False),
            NetflixPlanTable(name="Premium",           price=26.99, max_screens=4, has_4k=True),
        ]
        db.add_all(plans)
        db.commit()