

from flask import Flask, request, jsonify
from database import get_db, create_tables, seed_netflix_plans
from services import (
    register_user, login_user, get_user_profile,
    list_available_plans,
    subscribe, unsubscribe, reactivate, switch_plan,
    get_subscription_summary, get_subscription_history,
)
from exceptions import AppError

app = Flask(__name__)


# ─────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────

def success(data: dict | list, status: int = 200):
    """Wraps a successful response in a consistent envelope."""
    return jsonify({"ok": True, "data": data}), status


def error(message: str, status: int = 400):
    """Wraps an error response in a consistent envelope."""
    return jsonify({"ok": False, "error": message}), status


def get_db_session():
    """Gets a single DB session for use inside a route."""
    return next(get_db())


# ─────────────────────────────────────────
# ERROR HANDLER
# ─────────────────────────────────────────

@app.errorhandler(AppError)
def handle_app_error(e: AppError):
    """
    Catches any AppError (ValidationError, NotFoundError, AuthError, etc.)
    raised anywhere in the call stack and returns a clean JSON error response.
    """
    return error(e.message, e.status_code)


@app.errorhandler(Exception)
def handle_unexpected_error(e: Exception):
    """Catches any unhandled exception and returns a generic 500."""
    # return error(str(e),500)
    # print(e)
    return error("An unexpected error occurred. Please try again.", 500)


# ─────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────

@app.route("/auth/register", methods=["POST"])
def route_register():
    """
    POST /auth/register
    Body: { name, email, password }
    Returns: new user profile
    """
    body = request.get_json()
    db   = get_db_session()

    user = register_user(
        db,
        name     = body.get("name", ""),
        email    = body.get("email", ""),
        password = body.get("password", ""),
    )
    return success({"user_id": user.user_id, "email": user.email}, status=201)


@app.route("/auth/login", methods=["POST"])
def route_login():
    """
    POST /auth/login
    Body: { email, password }
    Returns: user profile on success
    Note: in production, this would return a JWT token instead
    """
    body = request.get_json()
    db   = get_db_session()

    user = login_user(
        db,
        email    = body.get("email", ""),
        password = body.get("password", ""),
    )
    return success({"user_id": user.user_id, "email": user.email, "name": user.name})


# ─────────────────────────────────────────
# USER ROUTES
# ─────────────────────────────────────────

@app.route("/users/<int:user_id>", methods=["GET"])
def route_get_user(user_id: int):
    """
    GET /users/<user_id>
    Returns: user profile (no password hash)
    """
    db      = get_db_session()
    profile = get_user_profile(db, user_id)
    return success(profile)


# ─────────────────────────────────────────
# PLAN ROUTES
# ─────────────────────────────────────────

@app.route("/plans", methods=["GET"])
def route_list_plans():
    """
    GET /plans
    Returns: all available Netflix plans
    """
    db    = get_db_session()
    plans = list_available_plans(db)
    return success(plans)


# ─────────────────────────────────────────
# SUBSCRIPTION ROUTES
# ─────────────────────────────────────────

@app.route("/users/<int:user_id>/subscription", methods=["GET"])
def route_get_subscription(user_id: int):
    """
    GET /users/<user_id>/subscription
    Returns: current subscription status and billing summary
    """
    db      = get_db_session()
    summary = get_subscription_summary(db, user_id)
    return success(summary)


@app.route("/users/<int:user_id>/subscription/history", methods=["GET"])
def route_get_subscription_history(user_id: int):
    """
    GET /users/<user_id>/subscription/history
    Returns: all past and present subscriptions for the user
    """
    db      = get_db_session()
    history = get_subscription_history(db, user_id)
    return success(history)


@app.route("/users/<int:user_id>/subscription", methods=["POST"])
def route_subscribe(user_id: int):
    """
    POST /users/<user_id>/subscription
    Body: { plan_id, billing_cycle }
    Creates a new Netflix subscription for the user.
    """
    body = request.get_json()
    db   = get_db_session()

    sub = subscribe(
        db,
        user_id       = user_id,
        plan_id       = body.get("plan_id"),
        billing_cycle = body.get("billing_cycle", "monthly"),
    )
    return success({
        "subscription_id": sub.subscription_id,
        "plan":            sub.plan.name,
        "status":          sub.status.value,
        "next_billing":    sub.next_billing_date.isoformat(),
    }, status=201)


@app.route("/users/<int:user_id>/subscription/cancel", methods=["POST"])
def route_unsubscribe(user_id: int):
    """
    POST /users/<user_id>/subscription/cancel
    Cancels the user's active subscription.
    Returns a confirmation with the access-until date.
    """
    db     = get_db_session()
    result = unsubscribe(db, user_id)
    return success(result)


@app.route("/users/<int:user_id>/subscription/reactivate", methods=["POST"])
def route_reactivate(user_id: int):
    """
    POST /users/<user_id>/subscription/reactivate
    Body: { subscription_id }
    Reactivates a previously cancelled subscription.
    """
    body = request.get_json()
    db   = get_db_session()

    sub = reactivate(
        db,
        user_id         = user_id,
        subscription_id = body.get("subscription_id"),
    )
    return success({
        "subscription_id": sub.subscription_id,
        "plan":            sub.plan.name,
        "status":          sub.status.value,
    })


@app.route("/users/<int:user_id>/subscription/switch", methods=["POST"])
def route_switch_plan(user_id: int):
    """
    POST /users/<user_id>/subscription/switch
    Body: { new_plan_id }
    Switches the user's active subscription to a different plan.
    """
    body = request.get_json()
    db   = get_db_session()

    result = switch_plan(
        db,
        user_id     = user_id,
        new_plan_id = body.get("new_plan_id"),
    )
    return success(result)


# ─────────────────────────────────────────
# APP STARTUP
# ─────────────────────────────────────────

if __name__ == "__main__":
    db = get_db_session()
    create_tables()
    seed_netflix_plans(db)
    app.run(debug=True, port=5000)

