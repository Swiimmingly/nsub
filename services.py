


from sqlalchemy.orm import Session
from database import UserTable, SubscriptionTable, get_db
from repositories import (
    create_user, get_user_by_id, get_user_by_email,
    get_all_plans, get_plan_by_id,
    create_subscription, get_subscription_by_id,
    get_subscriptions_by_user, get_active_subscription_by_user,
    cancel_subscription, reactivate_subscription, update_subscription_plan,
)
from models import BillingCycle, SubscriptionStatus
from exceptions import ValidationError, NotFoundError, AuthError
from utils import hash_password, verify_password, is_valid_email, get_password_weakness_reason
from datetime import datetime


# ─────────────────────────────────────────
# USER SERVICE
# ─────────────────────────────────────────

def register_user(db: Session, name: str, email: str, password: str) -> UserTable:
    """
    Registers a new user.
    - Validates email format and password strength
    - Checks no existing account with that email
    - Hashes password before storing
    """
    if not name or not name.strip():
        raise ValidationError("Name is required")

    if not is_valid_email(email):
        raise ValidationError("Invalid email address")

    weakness = get_password_weakness_reason(password)
    if weakness:
        raise ValidationError(weakness)

    existing = db.query(UserTable).filter(UserTable.email == email).first()
    if existing:
        raise ValidationError("An account with this email already exists")

    hashed = hash_password(password)
    return create_user(db, name=name, email=email, password_hash=hashed)


def login_user(db: Session, email: str, password: str) -> UserTable:
    """
    Authenticates a user by email and password.
    - Raises AuthError if credentials are wrong (never reveals which field failed)
    """
    try:
        user = get_user_by_email(db, email)
    except NotFoundError:
        raise AuthError("Invalid email or password")

    if not verify_password(password, user.password_hash):
        raise AuthError("Invalid email or password")

    return user


def get_user_profile(db: Session, user_id: int) -> dict:
    """Returns a safe, serializable user profile (no password hash)."""
    user = get_user_by_id(db, user_id)
    return {
        "user_id":    user.user_id,
        "name":       user.name,
        "email":      user.email,
        "created_at": user.created_at.isoformat(),
    }


# ─────────────────────────────────────────
# PLAN SERVICE
# ─────────────────────────────────────────

def list_available_plans(db: Session) -> list[dict]:
    """
    Returns all Netflix plans formatted for display.
    e.g. used to show the user their options before subscribing.
    """
    plans = get_all_plans(db)
    return [
        {
            "plan_id":     p.plan_id,
            "name":        p.name,
            "price":       p.price,
            "max_screens": p.max_screens,
            "has_4k":      p.has_4k,
            "billing_label": f"${p.price}/month",
        }
        for p in plans
    ]


# ─────────────────────────────────────────
# SUBSCRIPTION SERVICE
# ─────────────────────────────────────────

def subscribe(
    db: Session,
    user_id: int,
    plan_id: int,
    billing_cycle: str,         # accepts "monthly" or "yearly" as a plain string
) -> SubscriptionTable:
    """
    Creates a new Netflix subscription for a user.
    - Blocks duplicate active subscriptions
    - Validates the plan exists
    - Validates billing cycle input
    """
    # Block if user already has an active subscription
    existing = get_active_subscription_by_user(db, user_id)
    if existing:
        raise ValidationError(
            f"You already have an active {existing.plan.name} subscription. "
            "Please cancel it before subscribing to a new plan."
        )

    # Validate plan exists
    get_plan_by_id(db, plan_id)     # raises NotFoundError if missing

    # Validate and convert billing cycle
    try:
        cycle = BillingCycle(billing_cycle)
    except ValueError:
        raise ValidationError("Billing cycle must be 'monthly' or 'yearly'")

    return create_subscription(db, user_id=user_id, plan_id=plan_id, billing_cycle=cycle)


def unsubscribe(db: Session, user_id: int) -> dict:
    """
    Cancels the user's active subscription.
    - Confirms the subscription belongs to this user (prevents tampering)
    - Returns a confirmation summary
    """
    sub = get_active_subscription_by_user(db, user_id)
    if not sub:
        raise NotFoundError("You don't have an active subscription to cancel")

    cancelled = cancel_subscription(db, sub.subscription_id)

    return {
        "message":        "Your Netflix subscription has been cancelled.",
        "plan":           cancelled.plan.name,
        "cancelled_at":   cancelled.cancelled_at.isoformat(),
        "access_until":   cancelled.next_billing_date.isoformat(),  # access continues until next billing date
    }


def reactivate(db: Session, user_id: int, subscription_id: int) -> SubscriptionTable:
    """
    Reactivates a previously cancelled subscription.
    - Confirms ownership before reactivating
    - Blocks reactivation if already active
    """
    sub = get_subscription_by_id(db, subscription_id)

    if sub.user_id != user_id:
        raise AuthError("You do not have permission to modify this subscription")

    if sub.status == SubscriptionStatus.ACTIVE:
        raise ValidationError("This subscription is already active")

    return reactivate_subscription(db, subscription_id)


def switch_plan(db: Session, user_id: int, new_plan_id: int) -> dict:
    """
    Switches the user's active subscription to a different Netflix plan.
    - User must have an active subscription to switch
    - Validates the new plan exists
    - Prevents switching to the same plan
    """
    sub = get_active_subscription_by_user(db, user_id)
    if not sub:
        raise NotFoundError("You don't have an active subscription to switch")

    if sub.plan_id == new_plan_id:
        raise ValidationError("You are already on this plan")

    new_plan = get_plan_by_id(db, new_plan_id)      # raises NotFoundError if missing
    updated = update_subscription_plan(db, sub.subscription_id, new_plan_id)

    return {
        "message":   f"Successfully switched to {new_plan.name}.",
        "new_plan":  new_plan.name,
        "new_price": f"${new_plan.price}/month",
    }


def get_subscription_summary(db: Session, user_id: int) -> dict:
    """
    Returns the user's current subscription status and billing info.
    Used for the dashboard/home screen.
    """
    sub = get_active_subscription_by_user(db, user_id)
    print(sub)

    if not sub:
        return {"status": "cancelled", "message": "No active subscription"}

    days_left = (sub.next_billing_date - datetime.now()).days

    return {
        "status":             sub.status.value,
        "plan":               sub.plan.name,
        "price":              f"${sub.plan.price}/month",
        "billing_cycle":      sub.billing_cycle.value,
        "start_date":         sub.start_date.isoformat(),
        "next_billing_date":  sub.next_billing_date.isoformat(),
        "days_until_billing": max(days_left, 0),
        "max_screens":        sub.plan.max_screens,
        "has_4k":             sub.plan.has_4k,
    }


def get_subscription_history(db: Session, user_id: int) -> list[dict]:
    """
    Returns all past and present subscriptions for a user.
    Useful for a billing history screen.
    """
    subs = get_subscriptions_by_user(db, user_id)
    return [
        {
            "subscription_id": s.subscription_id,
            "plan":            s.plan.name,
            "price":           f"${s.plan.price}/month",
            "billing_cycle":   s.billing_cycle.value,
            "status":          s.status.value,
            "start_date":      s.start_date.isoformat(),
            "cancelled_at":    s.cancelled_at.isoformat() if s.cancelled_at else None,
        }
        for s in subs
    ]


#add how much money the user pays in subs function
#add how much money they have spent historically function
#add the reminders of paying date coming close function
## maybe what they could've bought instead
