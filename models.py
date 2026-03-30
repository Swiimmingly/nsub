from datetime import datetime
from enum import Enum


# ─────────────────────────────────────────
#  Enums
# ─────────────────────────────────────────

class SubscriptionStatus(Enum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    PAUSED = "paused"

class BillingCycle(Enum):
    MONTHLY = "monthly"
    YEARLY = "yearly"

# ─────────────────────────────────────────
# Models
# ─────────────────────────────────────────

class User:
    def __init__(self, user_id: int, name: str, email: str, password_hash: str):
        self.user_id       = user_id
        self.name          = name
        self.email         = email
        self.password_hash = password_hash
        self.created_at    = datetime.now()
        self.subscriptions = []         # list of Subscription objects

    def __repr__(self):
        return f"<User id={self.user_id} email={self.email}>"


class NetflixPlan:
    def __init__(self, plan_id: int, name: str, price: float, max_screens: int, has_4k: bool):
        self.plan_id     = plan_id
        self.name        = name           # e.g. "Standard", "Premium"
        self.price       = price          # monthly price in USD
        self.max_screens = max_screens    # simultaneous streams allowed
        self.has_4k      = has_4k

    def __repr__(self):
        return f"<NetflixPlan name={self.name} price=${self.price}>"


class Subscription:
    def __init__(
        self,
        subscription_id: int,
        user: User,
        plan: NetflixPlan,
        billing_cycle: BillingCycle,
        start_date: datetime,
    ):
        self.subscription_id = subscription_id
        self.user            = user
        self.plan            = plan
        self.billing_cycle   = billing_cycle
        self.start_date      = start_date
        self.next_billing_date = self._calculate_next_billing_date()
        self.status          = SubscriptionStatus.ACTIVE
        self.cancelled_at    = None       # set when user cancels

    def _calculate_next_billing_date(self) -> datetime:
        from dateutil.relativedelta import relativedelta
        if self.billing_cycle == BillingCycle.MONTHLY:
            return self.start_date + relativedelta(months=1)
        elif self.billing_cycle == BillingCycle.YEARLY:
            return self.start_date + relativedelta(years=1)

    def cancel(self):
        self.status       = SubscriptionStatus.CANCELLED
        self.cancelled_at = datetime.now()

    def pause(self):
        self.status = SubscriptionStatus.PAUSED

    def reactivate(self):
        self.status       = SubscriptionStatus.ACTIVE
        self.cancelled_at = None

    def is_active(self) -> bool:
        return self.status == SubscriptionStatus.ACTIVE

    def days_until_next_billing(self) -> int:
        delta = self.next_billing_date - datetime.now()
        return max(delta.days, 0)

    def __repr__(self):
        return (
            f"<Subscription id={self.subscription_id} "
            f"user={self.user.email} plan={self.plan.name} "
            f"status={self.status.value}>"
        )

