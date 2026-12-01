import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import ApiToken, User
from app.schemas.tokens import NewToken, TokenCreate, TokenOut
from app.services import tokens as svc

router = APIRouter(prefix="/api/tokens", tags=["tokens"])


@router.get("", response_model=list[TokenOut])
def list_tokens(
    user: User = Depends(current_user), db: Session = Depends(get_db)
) -> list[ApiToken]:
    return svc.list_tokens(db, user)


@router.post("", response_model=NewToken, status_code=status.HTTP_201_CREATED)
def create_token(
    body: TokenCreate, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> NewToken:
    token, raw = svc.create_token(db, user, body.name)
    db.commit()
    return NewToken(**TokenOut.model_validate(token).model_dump(), token=raw)


@router.delete("/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_token(
    token_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> None:
    token = svc.get_token(db, user, token_id)
    if token is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Token not found")
    db.delete(token)
    db.commit()
