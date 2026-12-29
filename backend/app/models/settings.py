import uuid
from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class UserSettings(Base):
    """One row per user, created the first time they save a setting. Times are
    minutes after midnight in the user's own timezone."""

    __tablename__ = "user_settings"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    bottles: Mapped[int] = mapped_column(Integer, default=3)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    wake_min: Mapped[int] = mapped_column(Integer, default=450)
    bed_min: Mapped[int] = mapped_column(Integer, default=1380)
    block_reminders: Mapped[bool] = mapped_column(Boolean, default=True)
    water_reminders: Mapped[bool] = mapped_column(Boolean, default=True)
    planning_reminder: Mapped[bool] = mapped_column(Boolean, default=True)
    planning_min: Mapped[int] = mapped_column(Integer, default=1290)
    lead_min: Mapped[int] = mapped_column(Integer, default=5)
    ambient_fireflies: Mapped[bool] = mapped_column(Boolean, default=True)
    rough_day_offer: Mapped[bool] = mapped_column(Boolean, default=True)
    vacation_until: Mapped[date | None] = mapped_column(Date)
