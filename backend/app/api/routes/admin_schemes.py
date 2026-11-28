"""Admin API for the Government Schemes module. Every endpoint requires an administrator."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.database import get_db
from app.schemas.government_scheme import (
    AdminSchemeDetail,
    AdminSchemeItem,
    AdminStats,
    ChangeLogOut,
    ResolveRequest,
    ReviewItemOut,
    SchemeUpdate,
    SchemeWrite,
    SyncLogOut,
    VerifyRequest,
)
from app.services.schemes import admin

router = APIRouter(prefix="/api/admin/schemes", tags=["Government Schemes Admin"],
                   dependencies=[Depends(require_admin)])


@router.get("/stats", response_model=AdminStats)
def admin_stats(db: Session = Depends(get_db)):
    return admin.stats(db)


@router.get("", response_model=list[AdminSchemeItem])
def admin_list(q: str | None = None, program_status: str | None = None, include_inactive: bool = True,
               db: Session = Depends(get_db)):
    return admin.list_schemes(db, q, program_status, include_inactive)


@router.post("", response_model=AdminSchemeDetail, status_code=status.HTTP_201_CREATED)
def admin_create(body: SchemeWrite, db: Session = Depends(get_db)):
    return admin.create(db, body.model_dump())


@router.get("/review-items", response_model=list[ReviewItemOut])
def admin_review_items(item_status: str = Query("open", alias="status"), kind: str | None = None,
                       db: Session = Depends(get_db)):
    return admin.review_items(db, item_status, kind)


@router.post("/review-items/{item_id}/resolve", response_model=ReviewItemOut)
def admin_resolve_item(item_id: int, body: ResolveRequest, db: Session = Depends(get_db)):
    return admin.resolve_review_item(db, item_id, body.status, body.note)


@router.get("/change-logs", response_model=list[ChangeLogOut])
def admin_change_logs(scheme_id: int | None = None, limit: int = Query(100, ge=1, le=500),
                      db: Session = Depends(get_db)):
    return admin.change_logs(db, scheme_id, limit)


@router.get("/sync-logs", response_model=list[SyncLogOut])
def admin_sync_logs(db: Session = Depends(get_db)):
    return admin.sync_logs(db)


@router.post("/sync", status_code=status.HTTP_202_ACCEPTED)
async def admin_trigger_sync():
    """Start a verification run now. Poll /sync-logs for the result."""
    if not admin.start_verification_run():
        raise HTTPException(status.HTTP_409_CONFLICT, "A verification run is already in progress.")
    return {"message": "Verification run started. Check sync logs for progress."}


@router.get("/{scheme_id}", response_model=AdminSchemeDetail)
def admin_get(scheme_id: str, db: Session = Depends(get_db)):
    return admin.detail(db, scheme_id)


@router.put("/{scheme_id}", response_model=AdminSchemeDetail)
def admin_update(scheme_id: int, body: SchemeUpdate, db: Session = Depends(get_db)):
    return admin.update(db, scheme_id, body.model_dump(exclude_unset=True))


@router.post("/{scheme_id}/verify", response_model=AdminSchemeDetail)
def admin_verify(scheme_id: int, body: VerifyRequest, db: Session = Depends(get_db)):
    return admin.verify(db, scheme_id, body.program_status, body.note)


@router.post("/{scheme_id}/deactivate", response_model=AdminSchemeDetail)
def admin_deactivate(scheme_id: int, db: Session = Depends(get_db)):
    return admin.set_active(db, scheme_id, False)


@router.post("/{scheme_id}/activate", response_model=AdminSchemeDetail)
def admin_activate(scheme_id: int, db: Session = Depends(get_db)):
    return admin.set_active(db, scheme_id, True)
