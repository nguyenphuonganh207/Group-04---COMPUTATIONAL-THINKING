"""Category lookup entity (COICOP Level 1 + Other) for dynamic filtering and labeling."""
from __future__ import annotations

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin

DEFAULT_CATEGORIES: list[dict] = [
    {"code": "01", "short_name": "Groceries", "name": "Food and non-alcoholic beverages", "color": "pink", "sort_order": 1},
    {"code": "02", "short_name": "Alcohol & Tobacco", "name": "Alcoholic beverages, tobacco and narcotics", "color": "yellow", "sort_order": 2},
    {"code": "03", "short_name": "Clothing", "name": "Clothing and footwear", "color": "pink", "sort_order": 3},
    {"code": "05", "short_name": "Household & DIY", "name": "Furnishings, household equipment and routine household maintenance", "color": "blue", "sort_order": 4},
    {"code": "06", "short_name": "Health", "name": "Health", "color": "purple", "sort_order": 5},
    {"code": "07", "short_name": "Transport", "name": "Transport", "color": "yellow", "sort_order": 6},
    {"code": "09", "short_name": "Recreation & Books", "name": "Recreation, sport and culture", "color": "green", "sort_order": 7},
    {"code": "11", "short_name": "Dining", "name": "Restaurants and accommodation services", "color": "blue", "sort_order": 8},
    {"code": "13", "short_name": "Personal Care", "name": "Personal care and miscellaneous goods and services", "color": "purple", "sort_order": 9},
    {"code": "Other", "short_name": "Other", "name": "Uncategorized / Needs review", "color": "yellow", "sort_order": 99},
]


class Category(TimestampMixin, Base):
    __tablename__ = "categories"

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    short_name: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    color: Mapped[str] = mapped_column(String(24), default="blue", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
