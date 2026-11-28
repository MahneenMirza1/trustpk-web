"""Public API for the Universities module."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.university import (
    AskUniversityAIRequest,
    AskUniversityAIResponse,
    MeritCalculationRequest,
    MeritCalculationResponse,
    ProgramResponse,
    UniversityCardResponse,
    UniversityDetailResponse,
)
from app.services.universities import catalog
from app.services.universities.assistant import answer_question
from app.services.universities.merit import calculate_merit

router = APIRouter(prefix="/api/universities", tags=["Universities"])


@router.get("", response_model=list[UniversityCardResponse])
def get_universities(
    search: str | None = Query(None, description="Search by university name, acronym, city, province, or program"),
    query: str | None = Query(None, description="Alias for search"),
    q: str | None = Query(None, description="Alias for search"),
    province: str | None = Query(None, description="Filter by province"),
    city: str | None = Query(None, description="Filter by city"),
    sector: str | None = Query(None, description="Filter by sector (public/private)"),
    degree: str | None = Query(None, description="Filter by degree level (BS/MS/PhD)"),
    status: str | None = Query(None, description="Filter by HEC recognition status (Recognized, Not Recognized, In Process)"),
    db: Session = Depends(get_db),
):
    """All universities matching the filters, as directory cards with a verification summary."""
    return catalog.search_universities(db, search=search or query or q or "", province=province, city=city,
                                       sector=sector, degree=degree, recognition=status)


@router.get("/meta/filters")
def get_filters_meta(db: Session = Depends(get_db)):
    """Distinct filter options for the university search."""
    return catalog.filter_options(db)


@router.get("/{university_id}", response_model=UniversityDetailResponse)
def get_university_detail(university_id: int, db: Session = Depends(get_db)):
    """Verification and admission profile of one university."""
    return catalog.university_detail(db, university_id)


@router.get("/{university_id}/programs", response_model=list[ProgramResponse])
def get_university_programs(
    university_id: int,
    search: str | None = Query(None, description="Search by program or department name"),
    q: str | None = Query(None, description="Alias for search"),
    department: str | None = Query(None, description="Filter by department"),
    degree: str | None = Query(None, description="Filter by degree level"),
    db: Session = Depends(get_db),
):
    return catalog.search_programs(db, university_id, search or q or "", department, degree)


@router.get("/{university_id}/programs/{program_id}", response_model=ProgramResponse)
def get_university_program(university_id: int, program_id: int, db: Session = Depends(get_db)):
    return catalog.get_program(db, university_id, program_id)


@router.post("/{university_id}/calculate-merit", response_model=MeritCalculationResponse)
def calculate_university_merit(university_id: int, request: MeritCalculationRequest, db: Session = Depends(get_db)):
    """Aggregate merit from the programme's official formula."""
    return calculate_merit(catalog.get_program(db, university_id, request.program_id), request.scores)


@router.post("/{university_id}/ask-ai", response_model=AskUniversityAIResponse)
def ask_university_ai(university_id: int, request: AskUniversityAIRequest, db: Session = Depends(get_db)):
    """Answers only from verified TrustPK data and points to official sources."""
    return answer_question(catalog.get_university(db, university_id), request.question)
