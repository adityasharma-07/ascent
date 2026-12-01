import secrets
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_token
from app.models import ApiToken, User

PREFIX = "asc_"


def create_token(db: Session, user: User, name: str) -> tuple[ApiToken, str]:
    """A new token and its raw value, which is only ever shown once."""
    raw = PREFIX + secrets.token_urlsafe(32)
    token = ApiToken(
        user_id=user.id, name=name.strip(), token_hash=hash_token(raw), prefix=raw[:10]
    )
    db.add(token)
    db.flush()
    return token, raw


def list_tokens(db: Session, user: User) -> list[ApiToken]:
    stmt = select(ApiToken).where(ApiToken.user_id == user.id).order_by(ApiToken.created_at)
    return list(db.scalars(stmt))


def get_token(db: Session, user: User, token_id: uuid.UUID) -> ApiToken | None:
    token = db.get(ApiToken, token_id)
    return token if token is not None and token.user_id == user.id else None


def user_for_token(db: Session, raw: str) -> User | None:
    if not raw.startswith(PREFIX):
        return None
    token = db.scalar(select(ApiToken).where(ApiToken.token_hash == hash_token(raw)))
    if token is None:
        return None
    token.last_used_at = datetime.now(UTC)
    db.commit()
    return db.get(User, token.user_id)
