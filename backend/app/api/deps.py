from datetime import UTC, datetime

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import hash_token
from app.database.session import get_db
from app.models import Session as LoginSession
from app.models import User

SESSION_COOKIE = "ascent_session"


def current_user(
    db: Session = Depends(get_db),
    ascent_session: str | None = Cookie(default=None),
) -> User:
    """The logged-in user, or 401."""
    if not ascent_session:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in")
    login = db.get(LoginSession, hash_token(ascent_session))
    if login is None or login.expires_at <= datetime.now(UTC):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired")
    user = db.get(User, login.user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in")
    return user
