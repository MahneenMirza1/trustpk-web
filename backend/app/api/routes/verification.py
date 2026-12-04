"""Public verification endpoint for news, websites, and schemes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.verification import KnowledgeChunk, TrustedSource, VerificationCheck
from app.schemas.verification import VerifyRequest, VerifyResponse
from app.services.verification.graph import run_verification
from app.services.verification.knowledge import sync_knowledge

router = APIRouter(prefix="/api/verify", tags=["Verification"])


@router.get("/stats")
def verification_stats(db: Session = Depends(get_db)) -> dict:
    sources = db.scalar(select(func.count()).select_from(TrustedSource).where(TrustedSource.is_active.is_(True))) or 0
    chunks = db.scalar(select(func.count()).select_from(KnowledgeChunk)) or 0
    return {"sources": int(sources), "passages": int(chunks)}


@router.post("", response_model=VerifyResponse)
def verify(body: VerifyRequest, db: Session = Depends(get_db)) -> dict:
    text = " ".join(body.text.split())
    url = body.url.strip()
    if body.kind == "website":
        text = ""
        if not url:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Enter the website address.")
    else:
        url = ""
        if not text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Paste the news or the scheme you want to check.",
            )
    if len(text) > 4000:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please keep the text under 4000 characters.")

    existing = db.scalar(select(func.count()).select_from(TrustedSource)) or 0
    if int(existing) == 0:
        sync_knowledge(db)

    result = run_verification(db, kind=body.kind, text=text, url=url)
    db.add(VerificationCheck(
        kind=body.kind,
        submitted_text=text[:2000] or None,
        submitted_url=url[:500] or None,
        verdict=result["verdict"],
        confidence=result["confidence"],
        detail={"summary": result["summary"]},
    ))
    db.commit()
    return result
