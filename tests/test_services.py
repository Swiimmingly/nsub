
import pytest
from services import (
    register_user, login_user, get_user_profile,
    list_available_plans,
    subscribe, unsubscribe, reactivate, switch_plan,
    get_subscription_summary, get_subscription_history,
)
from exceptions import ValidationError, NotFoundError, AuthError
from models import SubscriptionStatus


# ─────────────────────────────────────────
# REGISTER
# ─────────────────────────────────────────

class TestRegisterUser:

    def test_register_success(self, db):
        user = register_user(db, name="John", email="john@example.com", password="Secret123")
        assert user.user_id is not None
        assert user.email == "john@example.com"

    def test_register_missing_name(self, db):
        with pytest.raises(ValidationError, match="Name is required"):
            register_user(db, name="", email="john@example.com", password="Secret123")

    def test_register_invalid_email(self, db):
        with pytest.raises(ValidationError, match="Invalid email"):
            register_user(db, name="John", email="not-an-email", password="Secret123")

    def test_register_weak_password_too_short(self, db):
        with pytest.raises(ValidationError, match="8 characters"):
            register_user(db, name="John", email="john@example.com", password="asd")

    def test_register_weak_password_no_number(self, db):
        with pytest.raises(ValidationError, match="number"):
            register_user(db, name="John", email="john@example.com", password="Qwertyuio")

    def test_register_weak_password_no_uppercase(self, db):
        with pytest.raises(ValidationError, match="uppercase"):
            register_user(db, name="John", email="john@example.com", password="secret123")

    def test_register_duplicate_email(self, db, existing_user):
        with pytest.raises(ValidationError, match="already exists"):
            register_user(db, name="Other", email="John@example.com", password="Secret123")


# ─────────────────────────────────────────
# LOGIN
# ─────────────────────────────────────────

class TestLoginUser:

    def test_login_success(self, db, existing_user):
        user = login_user(db, email="John@example.com", password="Secret123")
        assert user.user_id == existing_user.user_id

    def test_login_wrong_password(self, db, existing_user):
        with pytest.raises(AuthError, match="Invalid email or password"):
            login_user(db, email="John@example.com", password="WrongPass1")

    def test_login_unknown_email(self, db):
        with pytest.raises(AuthError, match="Invalid email or password"):
            login_user(db, email="ghost@example.com", password="Secret123")

    def test_login_error_message_is_generic(self, db, existing_user):
        """Error message must never reveal whether email or password was wrong."""
        with pytest.raises(AuthError) as exc_info:
            login_user(db, email="ghost@example.com", password="Secret123")
        assert "email" not in exc_info.value.message.lower() or \
               "password" in exc_info.value.message.lower()


# ─────────────────────────────────────────
# USER PROFILE
# ─────────────────────────────────────────

class TestGetUserProfile:

    def test_profile_does_not_expose_password(self, db, existing_user):
        profile = get_user_profile(db, existing_user.user_id)
        assert "password_hash" not in profile
        assert "password" not in profile

    def test_profile_contains_expected_fields(self, db, existing_user):
        profile = get_user_profile(db, existing_user.user_id)
        assert "user_id" in profile
        assert "email" in profile
        assert "name" in profile
        assert "created_at" in profile

    def test_profile_unknown_user(self, db):
        with pytest.raises(NotFoundError):
            get_user_profile(db, user_id=9999)


# ─────────────────────────────────────────
# PLANS
# ─────────────────────────────────────────

class TestListPlans:

    def test_returns_all_three_plans(self, db, seeded_plans):
        plans = list_available_plans(db)
        assert len(plans) == 3

    def test_plan_has_expected_fields(self, db, seeded_plans):
        plans = list_available_plans(db)
        plan  = plans[0]
        assert "plan_id" in plan
        assert "name" in plan
        assert "price" in plan
        assert "max_screens" in plan
        assert "has_4k" in plan
        assert "billing_label" in plan

    def test_premium_plan_has_4k(self, db, seeded_plans):
        plans  = list_available_plans(db)
        premium = next(p for p in plans if p["name"] == "Premium")
        assert premium["has_4k"] is True


# ─────────────────────────────────────────
# SUBSCRIBE
# ─────────────────────────────────────────

class TestSubscribe:

    def test_subscribe_success(self, db, existing_user, seeded_plans):
        sub = subscribe(db, user_id=existing_user.user_id, plan_id=seeded_plans[1].plan_id, billing_cycle="monthly")
        assert sub.subscription_id is not None
        assert sub.status == SubscriptionStatus.ACTIVE

    def test_subscribe_sets_next_billing_date(self, db, existing_user, seeded_plans):
        sub = subscribe(db, user_id=existing_user.user_id, plan_id=seeded_plans[0].plan_id, billing_cycle="monthly")
        assert sub.next_billing_date > sub.start_date

    def test_subscribe_yearly_billing(self, db, existing_user, seeded_plans):
        sub = subscribe(db, user_id=existing_user.user_id, plan_id=seeded_plans[2].plan_id, billing_cycle="yearly")
        diff_days = (sub.next_billing_date - sub.start_date).days
        assert diff_days >= 365

    def test_subscribe_duplicate_blocked(self, db, subscribed_user, seeded_plans):
        with pytest.raises(ValidationError, match="already have an active"):
            subscribe(db, user_id=subscribed_user.user_id, plan_id=seeded_plans[2].plan_id, billing_cycle="monthly")

    def test_subscribe_invalid_plan(self, db, existing_user, seeded_plans):
        with pytest.raises(NotFoundError):
            subscribe(db, user_id=existing_user.user_id, plan_id=9999, billing_cycle="monthly")

    def test_subscribe_invalid_billing_cycle(self, db, existing_user, seeded_plans):
        with pytest.raises(ValidationError, match="monthly.*yearly|yearly.*monthly"):
            subscribe(db, user_id=existing_user.user_id, plan_id=seeded_plans[0].plan_id, billing_cycle="weekly")


# ─────────────────────────────────────────
# UNSUBSCRIBE
# ─────────────────────────────────────────

class TestUnsubscribe:

    def test_cancel_success(self, db, subscribed_user):
        result = unsubscribe(db, subscribed_user.user_id)
        assert "cancelled" in result["message"].lower()
        assert "access_until" in result

    def test_cancel_sets_status_to_cancelled(self, db, subscribed_user, seeded_plans):
        unsubscribe(db, subscribed_user.user_id)
        summary = get_subscription_summary(db, subscribed_user.user_id)
        assert summary["status"] == SubscriptionStatus.CANCELLED.value

    def test_cancel_no_active_subscription(self, db, existing_user):
        with pytest.raises(NotFoundError, match="You don't have an active subscription to cancel"):
            unsubscribe(db, existing_user.user_id)

    def test_cancel_twice_blocked(self, db, subscribed_user):
        unsubscribe(db, subscribed_user.user_id)
        with pytest.raises(NotFoundError):
            unsubscribe(db, subscribed_user.user_id)


# ─────────────────────────────────────────
# REACTIVATE
# ─────────────────────────────────────────

class TestReactivate:

    def test_reactivate_success(self, db, subscribed_user):
        unsubscribe(db, subscribed_user.user_id)
        summary = get_subscription_summary(db, subscribed_user.user_id)
        sub_id  = summary.get("subscription_id") or \
                  get_subscription_history(db, subscribed_user.user_id)[-1]["subscription_id"]

        reactivated = reactivate(db, user_id=subscribed_user.user_id, subscription_id=sub_id)
        assert reactivated.status == SubscriptionStatus.ACTIVE

    def test_reactivate_already_active_blocked(self, db, subscribed_user):
        history = get_subscription_history(db, subscribed_user.user_id)
        sub_id  = history[-1]["subscription_id"]
        with pytest.raises(ValidationError, match="already active"):
            reactivate(db, user_id=subscribed_user.user_id, subscription_id=sub_id)

    def test_reactivate_wrong_user_blocked(self, db, subscribed_user, seeded_plans):
        """A different user should not be able to reactivate someone else's subscription."""
        other = register_user(db, name="Other", email="other@example.com", password="Secret123")
        history = get_subscription_history(db, subscribed_user.user_id)
        sub_id  = history[-1]["subscription_id"]
        with pytest.raises(AuthError):
            reactivate(db, user_id=other.user_id, subscription_id=sub_id)


# ─────────────────────────────────────────
# SWITCH PLAN
# ─────────────────────────────────────────

class TestSwitchPlan:

    def test_switch_plan_success(self, db, subscribed_user, seeded_plans):
        premium = next(p for p in seeded_plans if p.name == "Premium")
        result  = switch_plan(db, user_id=subscribed_user.user_id, new_plan_id=premium.plan_id)
        assert "Premium" in result["new_plan"]

    def test_switch_to_same_plan_blocked(self, db, subscribed_user, seeded_plans):
        standard = next(p for p in seeded_plans if p.name == "Standard")
        with pytest.raises(ValidationError, match="already on this plan"):
            switch_plan(db, user_id=subscribed_user.user_id, new_plan_id=standard.plan_id)

    def test_switch_plan_no_active_subscription(self, db, existing_user, seeded_plans):
        with pytest.raises(NotFoundError):
            switch_plan(db, user_id=existing_user.user_id, new_plan_id=seeded_plans[2].plan_id)

    def test_switch_to_invalid_plan(self, db, subscribed_user):
        with pytest.raises(NotFoundError):
            switch_plan(db, user_id=subscribed_user.user_id, new_plan_id=9999)


# ─────────────────────────────────────────
# SUBSCRIPTION SUMMARY
# ─────────────────────────────────────────

class TestSubscriptionSummary:

    def test_summary_active_user(self, db, subscribed_user):
        summary = get_subscription_summary(db, subscribed_user.user_id)
        assert summary["status"] == "active"
        assert "plan" in summary
        assert "days_until_billing" in summary
        assert "next_billing_date" in summary

    def test_summary_no_subscription(self, db, existing_user):
        summary = get_subscription_summary(db, existing_user.user_id)
        assert summary["status"] == "cancelled"

    def test_summary_days_until_billing_is_positive(self, db, subscribed_user):
        summary = get_subscription_summary(db, subscribed_user.user_id)
        assert summary["days_until_billing"] >= 0


# ─────────────────────────────────────────
# SUBSCRIPTION HISTORY
# ─────────────────────────────────────────

class TestSubscriptionHistory:

    def test_history_returns_list(self, db, subscribed_user):
        history = get_subscription_history(db, subscribed_user.user_id)
        assert isinstance(history, list)
        assert len(history) == 1

    def test_history_grows_after_resubscribe(self, db, subscribed_user, seeded_plans):
        unsubscribe(db, subscribed_user.user_id)
        subscribe(db, user_id=subscribed_user.user_id, plan_id=seeded_plans[2].plan_id, billing_cycle="monthly")
        history = get_subscription_history(db, subscribed_user.user_id)
        assert len(history) == 2

    def test_history_cancelled_entry_has_cancelled_at(self, db, subscribed_user):
        unsubscribe(db, subscribed_user.user_id)
        history = get_subscription_history(db, subscribed_user.user_id)
        cancelled = next(h for h in history if h["status"] == "cancelled")
        assert cancelled["cancelled_at"] is not None

    def test_history_no_subscriptions(self, db, existing_user):
        history = get_subscription_history(db, existing_user.user_id)
        assert history == []
