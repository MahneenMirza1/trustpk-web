"""Admin API for the Scholarships module. Every endpoint requires an administrator."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.database import get_db
from app.schemas.scholarship import (
    AdminScholarshipDetail,
    AdminScholarshipItem,
    AdminStats,
    CandidateDecision,
    CandidateOut,
    ChangeLogOut,
    DuplicatePair,
    MergeRequest,
    ResolveRequest,
    ReviewItemOut,
    ScholarshipUpdate,
    ScholarshipWrite,
    SyncLogOut,
    VerifyRequest,
)
from app.services.scholarships import admin

router = APIRouter(prefix="/api/admin/scholarships", tags=["Scholarships Admin"],
                   dependencies=[Depends(require_admin)])


@router.get("/stats", response_model=AdminStats)
def admin_stats(db: Session = Depends(get_db)):
    return admin.stats(db)


@router.get("", response_model=list[AdminScholarshipItem])
def admin_list(db: Session = Depends(get_db)):
    return admin.list_scholarships(db)


@router.post("", response_model=AdminScholarshipDetail, status_code=status.HTTP_201_CREATED)
def admin_create(body: ScholarshipWrite, db: Session = Depends(get_db)):
    return admin.create(db, body.model_dump())


@router.get("/review-items", response_model=list[ReviewItemOut])
def admin_review_items(item_status: str = Query("open", alias="status"), db: Session = Depends(get_db)):
    return admin.review_items(db, item_status)


@router.post("/review-items/{item_id}/resolve", response_model=ReviewItemOut)
def admin_resolve(item_id: int, body: ResolveRequest, db: Session = Depends(get_db)):
    return admin.resolve_review_item(db, item_id, body.status, body.note)


@router.get("/candidates", response_model=list[CandidateOut])
def admin_candidates(cand_status: str = Query("pending", alias="status"), source: str | None = None,
                     db: Session = Depends(get_db)):
    return admin.candidates(db, cand_status, source)


@router.post("/candidates/approve", response_model=list[CandidateOut])
def admin_approve_candidates(body: CandidateDecision, db: Session = Depends(get_db)):
    """Publish candidates as 'Verification Pending' records (official link confirmed via the listing page)."""
    return admin.approve_candidates(db, body.ids, body.note)


@router.post("/candidates/reject", response_model=list[CandidateOut])
def admin_reject_candidates(body: CandidateDecision, db: Session = Depends(get_db)):
    return admin.reject_candidates(db, body.ids, body.note)


@router.get("/duplicates", response_model=list[DuplicatePair])
def admin_duplicates(db: Session = Depends(get_db)):
    return admin.duplicates(db)


@router.post("/duplicates/merge")
def admin_merge(body: MergeRequest, db: Session = Depends(get_db)):
    return admin.merge(db, body.keep_id, body.remove_id)


@router.get("/change-logs", response_model=list[ChangeLogOut])
def admin_change_logs(limit: int = Query(200, ge=1, le=500), db: Session = Depends(get_db)):
    return admin.change_logs(db, limit)


@router.get("/sync-logs", response_model=list[SyncLogOut])
def admin_sync_logs(db: Session = Depends(get_db)):
    return admin.sync_logs(db)


@router.post("/sync", status_code=status.HTTP_202_ACCEPTED)
async def admin_sync():
    if not admin.start_collection_run():
        raise HTTPException(status.HTTP_409_CONFLICT, "A data update is already running.")
    return {"message": "Data update started. Check sync logs for progress."}


@router.post("/expire-closed")
def admin_apply_date_rules(db: Session = Depends(get_db)):
    """Apply date rules now (close passed windows, open started windows, expire ended programmes)."""
    return admin.apply_date_rules(db)


@router.get("/{sid}", response_model=AdminScholarshipDetail)
def admin_get(sid: str, db: Session = Depends(get_db)):
    return admin.detail(db, sid)


@router.put("/{sid}", response_model=AdminScholarshipDetail)
def admin_update(sid: int, body: ScholarshipUpdate, db: Session = Depends(get_db)):
    return admin.update(db, sid, body.model_dump(exclude_unset=True))


@router.delete("/{sid}")
def admin_delete(sid: int, db: Session = Depends(get_db)):
    return admin.delete(db, sid)


@router.post("/{sid}/verify", response_model=AdminScholarshipDetail)
def admin_verify(sid: int, body: VerifyRequest, db: Session = Depends(get_db)):
    return admin.verify(db, sid, body.program_status, body.note)


@router.post("/{sid}/{action}", response_model=AdminScholarshipDetail)
def admin_set_status(sid: int, action: str, db: Session = Depends(get_db)):
    """action: activate, deactivate or expire."""
    return admin.set_status(db, sid, action)
