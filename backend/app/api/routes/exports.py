from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models import Company, Export, User
from app.schemas import ExportRequest
from app.services import exporter
from app.services.filters import apply_filters, apply_sort

router = APIRouter(prefix="/api/export", tags=["exports"])


@router.post("")
def export_companies(
    body: ExportRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> Response:
    q = apply_filters(db.query(Company), body.filters or {})
    q = apply_sort(q, body.filters.get("sort"), body.filters.get("order", "desc"))
    # Cap export size to protect memory; UI warns beyond this.
    rows = q.limit(100_000).all()

    content, media_type = exporter.render(body.format, rows)

    db.add(
        Export(
            format=body.format, filters=body.filters, row_count=len(rows),
            status="done", created_by=user.id,
        )
    )
    db.commit()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"rabbit-companies-{stamp}.{body.format}"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
