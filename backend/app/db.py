"""In-memory data layer.

Swap this module for SQLAlchemy / SQLModel when you add real persistence. Routers
only call the functions below, so the rest of the app won't need to change.
"""
from dataclasses import dataclass

from .security import hash_password

DEMO_EMAIL = "alex.morgan@example.com"


@dataclass
class User:
    id: str
    email: str
    name: str
    password_hash: str
    is_demo: bool = False


_USERS: dict[str, User] = {
    "u_demo": User(
        id="u_demo",
        email=DEMO_EMAIL,
        name="Alex Morgan",
        password_hash=hash_password("demopassword"),
        is_demo=True,
    )
}


def get_user_by_email(email: str) -> User | None:
    email = email.strip().lower()
    return next((u for u in _USERS.values() if u.email == email), None)


def get_user_by_id(user_id: str) -> User | None:
    return _USERS.get(user_id)


# Monthly figures are stored in cents to avoid float rounding on money.
def get_month_summary(user_id: str) -> dict:
    return {
        "month": "November",
        "total_spent_cents": 245860,
        "receipts_count": 48,
        "budget_left_cents": 74140,
    }
