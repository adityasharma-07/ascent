from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import User
from app.models.settings import UserSettings
from app.schemas.settings import DEFAULTS, SettingsIn, SettingsOut


def get_settings(db: Session, user: User) -> SettingsOut:
    row = db.get(UserSettings, user.id)
    if row is None:
        return SettingsOut(**DEFAULTS.model_dump())
    return SettingsOut.model_validate(row)


def save_settings(db: Session, user: User, body: SettingsIn) -> SettingsOut:
    """An upsert, because two tabs (or React's double effect in development) can save at once."""
    values = {"user_id": user.id, **body.model_dump()}
    stmt = insert(UserSettings).values(**values)
    db.execute(stmt.on_conflict_do_update(index_elements=["user_id"], set_=body.model_dump()))
    db.flush()
    row = db.get(UserSettings, user.id)
    db.refresh(row)
    return SettingsOut.model_validate(row)


def water_goal_quarters(db: Session, user: User) -> int:
    bottles = db.scalar(select(UserSettings.bottles).where(UserSettings.user_id == user.id))
    return (bottles or DEFAULTS.bottles) * 4
