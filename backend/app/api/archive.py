from datetime import date

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import User
from app.schemas.archive import RestoreResult
from app.services import archive as svc

router = APIRouter(prefix="/api/archive", tags=["archive"])


@router.get("")
def export(user: User = Depends(current_user), db: Session = Depends(get_db)) -> StreamingResponse:
    """Everything the user has saved, as one zip."""
    data = svc.write_zip(db, user)

    def chunks():
        try:
            while block := data.read(1024 * 256):
                yield block
        finally:
            data.close()

    name = f"ascent-archive-{date.today().isoformat()}.zip"
    return StreamingResponse(
        chunks(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@router.post("/restore", response_model=RestoreResult)
def restore(
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> RestoreResult:
    """Add what is missing from an archive. Existing data is never changed or removed."""
    result = svc.restore(db, user, file.file)
    db.commit()
    return result
