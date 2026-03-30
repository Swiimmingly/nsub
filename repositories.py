
from sqlalchemy.orm import Session
from database import UserTable, NetflixPlanTable, SubscriptionTable
from models import SubscriptionStatus, BillingCycle
from exceptions import NotFoundError
from datetime import datetime
from dateutil.relativedelta import relativedelta


# ─────────────────────────────────────────
# USER REPO
# ─────────────────────────────────────────

def create_user(db: Session, name: str, email: str, password_hash: str) -> UserTable:
    user = UserTable(name=name, email=email, password_hash=password_hash)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def get_user_by_id(db: Session, user_id: int) -> UserTable:
    user = db.query(UserTable).filter(UserTable.user_id == user_id).first()
    if not user:
        raise NotFoundError(f"User {user_id} not found")
    return user

def get_user_by_email(db: Session, email: str) -> UserTable:
    user = db.query(UserTable).filter(UserTable.email == email).first()
    if not user:
        raise NotFoundError(f"No user with email {email}")
    return user

def delete_user(db: Session, user_id: int) -> None:
    user = get_user_by_id(db, user_id)
    db.delete(user)
    db.commit()


# ─────────────────────────────────────────
# NETFLIX PLAN REPO
# ─────────────────────────────────────────

def get_all_plans(db: Session) -> list[NetflixPlanTable]:
    return db.query(NetflixPlanTable).all()

def get_plan_by_id(db: Session, plan_id: int) -> NetflixPlanTable:
    plan = db.query(NetflixPlanTable).filter(NetflixPlanTable.plan_id == plan_id).first()
    if not plan:
        raise NotFoundError(f"Plan {plan_id} not found")
    return plan


# ─────────────────────────────────────────
# SUBSCRIPTION REPO
# ─────────────────────────────────────────

def create_subscription(
    db: Session,
    user_id: int,
    plan_id: int,
    billing_cycle: BillingCycle,
) -> SubscriptionTable:
    start = datetime.now()
    next_billing = (
        start + relativedelta(months=1)
        if billing_cycle == BillingCycle.MONTHLY
        else start + relativedelta(years=1)
    )
    sub = SubscriptionTable(
        user_id=user_id,
        plan_id=plan_id,
        billing_cycle=billing_cycle,
        start_date=start,
        next_billing_date=next_billing,
        status=SubscriptionStatus.ACTIVE,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub

def get_subscription_by_id(db: Session, subscription_id: int) -> SubscriptionTable:
    sub = db.query(SubscriptionTable).filter(
        SubscriptionTable.subscription_id == subscription_id
    ).first()
    if not sub:
        raise NotFoundError(f"Subscription {subscription_id} not found")
    return sub

def get_subscriptions_by_user(db: Session, user_id: int) -> list[SubscriptionTable]:
    return db.query(SubscriptionTable).filter(
        SubscriptionTable.user_id == user_id).order_by(SubscriptionTable.start_date.desc()   # ← most recent first
    ).all()

def get_active_subscription_by_user(db: Session, user_id: int) -> SubscriptionTable | None:
    """Returns the user's current active Netflix subscription, or None."""
    return db.query(SubscriptionTable).filter(
        SubscriptionTable.user_id == user_id,
        SubscriptionTable.status == SubscriptionStatus.ACTIVE,
    ).first()

def cancel_subscription(db: Session, subscription_id: int) -> SubscriptionTable:
    sub = get_subscription_by_id(db, subscription_id)
    sub.status = SubscriptionStatus.CANCELLED
    sub.cancelled_at = datetime.now()
    db.commit()
    db.refresh(sub)
    return sub

def reactivate_subscription(db: Session, subscription_id: int) -> SubscriptionTable:
    sub = get_subscription_by_id(db, subscription_id)
    sub.status = SubscriptionStatus.ACTIVE
    sub.cancelled_at = None
    db.commit()
    db.refresh(sub)
    return sub

def update_subscription_plan(
    db: Session, subscription_id: int, new_plan_id: int
) -> SubscriptionTable:
    sub = get_subscription_by_id(db, subscription_id)
    sub.plan_id = new_plan_id
    db.commit()
    db.refresh(sub)
    return sub
