import uuid
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import Block, BlockState, User
from app.schemas.blocks import BlockCreate, BlockOut, BlockUpdate, ImportResult, ImportWarning
from app.services import blocks as svc
from app.services import csv_import, fireflies, photos

router = APIRouter(prefix="/api/blocks", tags=["blocks"])


def _owned(db: Session, user: User, block_id: uuid.UUID) -> Block:
    block = svc.get_block(db, user, block_id)
    if block is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Block not found")
    return block


@router.get("", response_model=list[BlockOut])
def list_blocks(
    day: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> list[Block]:
    return svc.blocks_for_day(db, user, day)


@router.post("", response_model=BlockOut, status_code=status.HTTP_201_CREATED)
def create_block(
    body: BlockCreate, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Block:
    needs_photo = (
        body.needs_photo
        if body.needs_photo is not None
        else svc.default_needs_photo(db, user, body.title)
    )
    block = Block(
        user_id=user.id,
        **body.model_dump(exclude={"needs_photo"}),
        needs_photo=needs_photo,
    )
    db.add(block)
    db.commit()
    return block


@router.patch("/{block_id}", response_model=BlockOut)
def update_block(
    block_id: uuid.UUID,
    body: BlockUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Block:
    block = _owned(db, user, block_id)
    changes = body.model_dump(exclude_unset=True, exclude={"remember_photo_choice"})
    for field, value in changes.items():
        setattr(block, field, value)
    if block.end_min <= block.start_min:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "end_min must be after start_min"
        )
    if body.needs_photo is not None and body.remember_photo_choice:
        svc.set_photo_opt_out(db, user, block.title, opted_out=not body.needs_photo)
    db.commit()
    return block


@router.delete("/{block_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_block(
    block_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> None:
    db.delete(_owned(db, user, block_id))
    db.commit()


@router.post("/{block_id}/complete", response_model=BlockOut)
async def complete_block(
    block_id: uuid.UUID,
    photo: UploadFile | None = File(default=None),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Block:
    block = _owned(db, user, block_id)
    photo_id = None
    if photo is not None:
        photo_id = (await photos.save_upload(db, user, photo)).id
    try:
        svc.complete(block, photo_id)
    except svc.PhotoRequired:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "This block needs a photo"
        ) from None
    fireflies.save_from_block(db, user, block)
    db.commit()
    return block


@router.post("/{block_id}/uncomplete", response_model=BlockOut)
def uncomplete_block(
    block_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Block:
    block = _owned(db, user, block_id)
    svc.uncomplete(block)
    db.commit()
    return block


@router.post("/{block_id}/skip", response_model=BlockOut)
def skip_block(
    block_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Block:
    block = _owned(db, user, block_id)
    block.state = BlockState.planned if block.state == BlockState.skipped else BlockState.skipped
    db.commit()
    return block


@router.post("/import", response_model=ImportResult)
async def import_csv(
    file: UploadFile = File(...),
    replace: bool = True,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> ImportResult:
    """Import a day-plan CSV. With replace=true, unfinished blocks on the
    imported days are replaced; finished blocks are always kept."""
    text = (await file.read()).decode("utf-8", errors="replace")
    parsed = csv_import.parse(text)
    days = sorted({row.day for row in parsed.rows})
    if replace:
        for day in days:
            for old in svc.blocks_for_day(db, user, day):
                if old.state != BlockState.done:
                    db.delete(old)
    for row in parsed.rows:
        db.add(
            Block(
                user_id=user.id,
                day=row.day,
                title=row.title,
                category=row.category,
                start_min=row.start_min,
                end_min=row.end_min,
                notes=row.notes,
                is_optional=row.is_optional,
                needs_photo=not row.photo_optional and svc.default_needs_photo(db, user, row.title),
                source="csv",
            )
        )
    db.commit()
    return ImportResult(
        imported=len(parsed.rows),
        days=days,
        warnings=[ImportWarning(**vars(w)) for w in parsed.warnings],
    )
