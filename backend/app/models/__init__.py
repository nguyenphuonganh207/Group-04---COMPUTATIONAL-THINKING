"""ORM Entity package for Smart Receipt (Phase 1: User auth on Supabase)."""
from .base import Base, TimestampMixin
from .user import User

__all__ = [
    "Base",
    "TimestampMixin",
    "User",
]
