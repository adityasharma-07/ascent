from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import User
from app.services import push as svc

router = APIRouter(prefix="/api/push", tags=["push"])


class Keys(BaseModel):
    p256dh: str
    auth: str


class SubscriptionIn(BaseModel):
    endpoint: str
    keys: Keys


class EndpointIn(BaseModel):
    endpoint: str


@router.get("/key")
def get_key(db: Session = Depends(get_db)) -> dict[str, str]:
    return {"public_key": svc.public_key(db)}


@router.post("/subscribe", status_code=status.HTTP_204_NO_CONTENT)
def subscribe(
    body: SubscriptionIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> None:
    svc.subscribe(db, user, body.endpoint, body.keys.p256dh, body.keys.auth)
    db.commit()


@router.post("/unsubscribe", status_code=status.HTTP_204_NO_CONTENT)
def unsubscribe(
    body: EndpointIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> None:
    svc.unsubscribe(db, user, body.endpoint)
    db.commit()


@router.post("/test")
def send_test(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict[str, int]:
    sent = svc.notify(db, user.id, "Ascent", "Notifications are on.")
    if sent == 0:
        raise HTTPException(status.HTTP_409_CONFLICT, "No device is subscribed")
    return {"sent": sent}
