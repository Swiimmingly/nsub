
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base, NetflixPlanTable, UserTable
from utils import hash_password

# ─────────────────────────────────────────
# TEST DATABASE
# ─────────────────────────────────────────

TEST_DATABASE_URL = "sqlite:///test.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture(scope="function")
def db():
    """
    Creates a fresh DB for every test function.
    Drops and recreates all tables so tests never share state.
    """
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()


# ─────────────────────────────────────────
# SEEDED DATA FIXTURES
# ─────────────────────────────────────────

@pytest.fixture
def seeded_plans(db):
    """Inserts all three Netflix plans into the test DB."""
    plans = [
        NetflixPlanTable(name="Standard with Ads", price=8.99,  max_screens=2, has_4k=False),
        NetflixPlanTable(name="Standard",          price=19.49, max_screens=2, has_4k=False),
        NetflixPlanTable(name="Premium",           price=26.99, max_screens=4, has_4k=True),
    ]
    db.add_all(plans)
    db.commit()
    return plans


@pytest.fixture
def existing_user(db):
    """Creates a single test user in the DB."""
    user = UserTable(
        name          = "John Doe",
        email         = "John@example.com",
        password_hash = hash_password("Secret123"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def subscribed_user(db, existing_user, seeded_plans):
    """
    Creates a user who already has an active Standard subscription.
    Useful for tests that need a pre-existing subscription to act on.
    """
    from services import subscribe
    from models import BillingCycle
    subscribe(db, user_id=existing_user.user_id, plan_id=seeded_plans[1].plan_id, billing_cycle="monthly")
    return existing_user