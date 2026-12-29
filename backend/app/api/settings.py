from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import User
from app.schemas.settings import SettingsIn, SettingsOut
from app.services import settings as svc

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=SettingsOut)
def read_settings(user: User = Depends(current_user), db: Session = Depends(get_db)) -> SettingsOut:
    return svc.get_settings(db, user)


@router.put("", response_model=SettingsOut)
def write_settings(
    body: SettingsIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> SettingsOut:
    saved = svc.save_settings(db, user, body)
    db.commit()
    return saved
