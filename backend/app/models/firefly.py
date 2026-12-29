import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, false, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.photo import Photo


class Firefly(Base):
    """A saved moment: a title, an optional caption and one or more photos."""

    __tablename__ = "fireflies"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    day: Mapped[date] = mapped_column(Date, index=True)
    title: Mapped[str] = mapped_column(String(120))
    caption: Mapped[str | None] = mapped_column(Text)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # Set when the firefly came from completing a "Firefly ..." block in the plan.
    block_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("blocks.id", ondelete="SET NULL"), unique=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    photos: Mapped[list["FireflyPhoto"]] = relationship(
        order_by="FireflyPhoto.sort_index", cascade="all, delete-orphan", lazy="selectin"
    )


class FireflyPhoto(Base):
    __tablename__ = "firefly_photos"

    firefly_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("fireflies.id", ondelete="CASCADE"), primary_key=True
    )
    photo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("photos.id", ondelete="CASCADE"), primary_key=True
    )
    sort_index: Mapped[int] = mapped_column(Integer)

    photo: Mapped["Photo"] = relationship(lazy="selectin")
