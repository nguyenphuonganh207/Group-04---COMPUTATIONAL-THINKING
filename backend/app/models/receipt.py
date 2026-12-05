import uuid
from .base import Base, TimestampMixin
from sqlalchemy import Boolean, CheckConstraint, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

class Receipt (TimestampMixin, Base):
    __tablename__ = "receipts"
    __table_args__ = (
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key = True
    )
