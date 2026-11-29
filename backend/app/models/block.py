import enum
import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class BlockState(enum.StrEnum):
    planned = "planned"
    done = "done"
    skipped = "skipped"


class Block(Base):
    """One block of a day's plan. Minutes are from the day's midnight and may
    exceed 1440 for blocks that run past midnight."""

    __tablename__ = "blocks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    day: Mapped[date] = mapped_column(Date, index=True)
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(30), default="other")
    start_min: Mapped[int] = mapped_column(Integer)
    end_min: Mapped[int] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)
    is_optional: Mapped[bool] = mapped_column(Boolean, default=False)
    needs_photo: Mapped[bool] = mapped_column(Boolean, default=True)
    state: Mapped[BlockState] = mapped_column(
        Enum(BlockState, name="block_state", native_enum=False), default=BlockState.planned
    )
    photo_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("photos.id", ondelete="SET NULL"))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source: Mapped[str] = mapped_column(String(20), default="manual")  # manual / csv / ai
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PhotoOptOut(Base):
    """Tasks the user said don't need a photo, remembered by normalized title."""

    __tablename__ = "photo_opt_outs"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    task_key: Mapped[str] = mapped_column(String(200), primary_key=True)


def task_key(title: str) -> str:
    return " ".join(title.split()).lower()
