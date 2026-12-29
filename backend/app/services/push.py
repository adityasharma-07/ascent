"""Web Push: the signing key, saving subscriptions, and sending one notification."""

import base64
import json
import logging
import uuid

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid02
from pywebpush import WebPushException, webpush
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.models.push import AppSecret, PushSubscription

log = logging.getLogger("ascent.push")

# Browsers reject a push whose sender can't be identified; this is a contact URI, not a mailbox.
VAPID_CLAIM_SUBJECT = "mailto:noreply@ascent.invalid"
_KEY_NAME = "vapid_private_pem"

# Swapped out in tests so nothing leaves the machine.
send_push = webpush


def _private_pem(db: Session) -> str:
    row = db.get(AppSecret, _KEY_NAME)
    if row is not None:
        return row.value
    vapid = Vapid02()
    vapid.generate_keys()
    pem = vapid.private_pem().decode()
    db.add(AppSecret(name=_KEY_NAME, value=pem))
    try:
        db.commit()
    except IntegrityError:
        # Another worker made one first; use theirs.
        db.rollback()
        return db.get(AppSecret, _KEY_NAME).value  # type: ignore[union-attr]
    return pem


def public_key(db: Session) -> str:
    """The key the browser needs to subscribe, as unpadded base64url."""
    vapid = Vapid02.from_pem(_private_pem(db).encode())
    raw = vapid.public_key.public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def subscribe(db: Session, user: User, endpoint: str, p256dh: str, auth: str) -> None:
    row = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == endpoint))
    if row is None:
        row = PushSubscription(user_id=user.id, endpoint=endpoint, p256dh=p256dh, auth=auth)
    row.user_id, row.p256dh, row.auth = user.id, p256dh, auth
    db.add(row)
    db.flush()


def unsubscribe(db: Session, user: User, endpoint: str) -> None:
    row = db.scalar(
        select(PushSubscription).where(
            PushSubscription.endpoint == endpoint, PushSubscription.user_id == user.id
        )
    )
    if row is not None:
        db.delete(row)
        db.flush()


def subscriptions(db: Session, user_id: uuid.UUID) -> list[PushSubscription]:
    return list(db.scalars(select(PushSubscription).where(PushSubscription.user_id == user_id)))


def notify(db: Session, user_id: uuid.UUID, title: str, body: str, url: str = "/") -> int:
    """Send to every subscription the user has; returns how many accepted it.
    A subscription the push service says is gone (404 or 410) is deleted."""
    pem = _private_pem(db)
    sent = 0
    for sub in subscriptions(db, user_id):
        try:
            send_push(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=json.dumps({"title": title, "body": body, "url": url}),
                vapid_private_key=Vapid02.from_pem(pem.encode()),
                vapid_claims={"sub": VAPID_CLAIM_SUBJECT},
                timeout=10,
            )
            sent += 1
        except WebPushException as e:
            status = getattr(e.response, "status_code", None)
            if status in (404, 410):
                db.delete(sub)
            else:
                log.warning("push failed (%s): %s", status, e)
        except Exception:
            log.exception("push failed")
    db.commit()
    return sent
