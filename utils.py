import bcrypt
import re
import secrets
import string
from datetime import datetime


# ─────────────────────────────────────────
# PASSWORD HASHING
# ─────────────────────────────────────────

def hash_password(plain: str) -> str:
    """Hashes a plain-text password using bcrypt. Returns a hashed string."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Returns True if plain matches the hashed password, False otherwise."""
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


# ─────────────────────────────────────────
# VALIDATION HELPERS
# ─────────────────────────────────────────

def is_valid_email(email: str) -> bool:
    """Basic email format check using regex."""
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w{2,}$"
    return bool(re.match(pattern, email))


def is_strong_password(password: str) -> bool:
    """
    Returns True if password meets minimum requirements:
    - At least 8 characters
    - At least one digit
    - At least one uppercase letter
    """
    if len(password) < 8:
        return False
    if not any(c.isdigit() for c in password):
        return False
    if not any(c.isupper() for c in password):
        return False
    return True


def get_password_weakness_reason(password: str) -> str | None:
    """
    Returns a human-readable reason if password is weak, None if it's fine.
    Used to give the user specific feedback.
    """
    if len(password) < 8:
        return "Password must be at least 8 characters"
    if not any(c.isdigit() for c in password):
        return "Password must contain at least one number"
    if not any(c.isupper() for c in password):
        return "Password must contain at least one uppercase letter"
    return None


# ─────────────────────────────────────────
# TOKEN GENERATION
# ─────────────────────────────────────────

def generate_token(length: int = 32) -> str:
    """Generates a secure random token. Used for password resets, session tokens, etc."""
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


# ─────────────────────────────────────────
# DATE HELPERS
# ─────────────────────────────────────────

def format_date(dt: datetime) -> str:
    """Returns a human-readable date string e.g. 'March 22, 2026'"""
    return dt.strftime("%B %d, %Y")


def days_between(start: datetime, end: datetime) -> int:
    """Returns the number of days between two datetimes. Always positive."""
    return abs((end - start).days)


def is_past(dt: datetime) -> bool:
    """Returns True if the given datetime is in the past."""
    return dt < datetime.now()


# ─────────────────────────────────────────
# STRING HELPERS
# ─────────────────────────────────────────

def truncate(text: str, max_length: int = 50) -> str:
    """Truncates a string and adds ellipsis if it exceeds max_length."""
    return text if len(text) <= max_length else text[:max_length - 3] + "..."


def capitalize_words(text: str) -> str:
    """Capitalizes the first letter of each word."""
    return text.title()