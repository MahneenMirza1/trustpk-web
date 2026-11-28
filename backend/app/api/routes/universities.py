from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import cast, or_, select, String
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.program import Program
from app.models.university import University
from app.schemas.university import (
    AskUniversityAIRequest,
    AskUniversityAIResponse,
    DepartmentProgramsResponse,
    MeritCalculationRequest,
    MeritCalculationResponse,
    ProgramResponse,
    UniversityCardResponse,
    UniversityDetailResponse,
)
from app.services.universities.assistant import answer_question
from app.services.universities.cards import build_card
from app.services.universities.merit import calculate_merit
from app.services.universities.search import matches_search_query

router = APIRouter(
    prefix="/api/universities",
    tags=["Universities"],
)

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
    """Return all universities with verification summary for card view."""
    search_val = search if isinstance(search, str) else None
    query_val = query if isinstance(query, str) else None
    q_val = q if isinstance(q, str) else None
    province_val = province if isinstance(province, str) else None
    city_val = city if isinstance(city, str) else None
    sector_val = sector if isinstance(sector, str) else None
    degree_val = degree if isinstance(degree, str) else None
    status_val = status if isinstance(status, str) else None

    query_stmt = select(University).order_by(University.name.asc())

    if province_val and province_val.strip():
        query_stmt = query_stmt.where(University.province.ilike(f"%{province_val.strip()}%"))

    if city_val and city_val.strip():
        query_stmt = query_stmt.where(University.city.ilike(f"%{city_val.strip()}%"))

    if sector_val and sector_val.strip():
        norm_sector = sector_val.strip().lower()
        # Cast custom PostgreSQL enum 'university_sector' to String to avoid undefined ~~* operator error
        query_stmt = query_stmt.where(cast(University.sector, String).ilike(f"%{norm_sector}%"))

    if status_val and status_val.strip():
        norm_status = status_val.strip().lower()
        if any(term in norm_status for term in ["not", "unrecog", "fake", "illegal"]):
            query_stmt = query_stmt.where(
                or_(
                    University.hec_recognition_status.ilike("%not recognized%"),
                    University.hec_recognition_status.ilike("%unrecognized%"),
                    University.hec_recognition_status.ilike("%fake%"),
                    University.hec_recognition_status.ilike("%illegal%"),
                )
            )
        elif any(term in norm_status for term in ["process", "review", "provisional"]):
            query_stmt = query_stmt.where(
                or_(
                    University.hec_recognition_status.ilike("%process%"),
                    University.hec_recognition_status.ilike("%review%"),
                    University.hec_recognition_status.ilike("%provisional%"),
                )
            )
        elif "recog" in norm_status:
            query_stmt = query_stmt.where(
                University.hec_recognition_status.ilike("%recognized%"),
                ~University.hec_recognition_status.ilike("%not%"),
                ~University.hec_recognition_status.ilike("%unrecognized%"),
                ~University.hec_recognition_status.ilike("%fake%"),
                ~University.hec_recognition_status.ilike("%illegal%"),
            )

    universities = db.scalars(query_stmt).all()

    cards: list[UniversityCardResponse] = []
    active_search = (search_val or query_val or q_val or "").strip()
    norm_degree = degree_val.strip().lower() if degree_val and degree_val.strip() else None

    for u in universities:
        programs = u.programs

        # Degree filter
        if norm_degree:
            matching_degree = any(
                norm_degree == p.degree_level.lower() or norm_degree in p.name.lower()
                for p in programs
            )
            if not matching_degree:
                continue

        # Search filter
        if active_search and not matches_search_query(u, active_search):
            continue

        cards.append(build_card(u))

    return cards


@router.get("/meta/filters")
def get_filters_meta(db: Session = Depends(get_db)):
    """Return distinct filter options for universities search."""
    universities = db.scalars(select(University)).all()

    provinces = sorted({u.province for u in universities if u.province})
    cities = sorted({u.city for u in universities if u.city})
    sectors = ["public", "private"]
    degrees = ["BS", "MS", "PhD"]
    statuses = ["Recognized", "Not Recognized", "In Process"]

    return {
        "provinces": provinces,
        "cities": cities,
        "sectors": sectors,
        "degrees": degrees,
        "statuses": statuses,
    }


@router.get("/{university_id}", response_model=UniversityDetailResponse)
def get_university_detail(university_id: int, db: Session = Depends(get_db)):
    """Return comprehensive verification and admission profile for a university."""
    university = db.scalar(select(University).where(University.id == university_id))

    if not university:
        raise HTTPException(status_code=404, detail="University not found.")

    # Group programs by department/school
    dept_map: dict[str, list[Program]] = {}
    for p in university.programs:
        dept_name = p.department or "General Faculty"
        if dept_name not in dept_map:
            dept_map[dept_name] = []
        dept_map[dept_name].append(p)

    departments_list = [
        DepartmentProgramsResponse(
            department=d_name,
            programs_count=len(d_progs),
            programs=[ProgramResponse.model_validate(dp) for dp in d_progs],
        )
        for d_name, d_progs in sorted(dept_map.items())
    ]

    res = UniversityDetailResponse.model_validate(university)
    res.departments = departments_list
    return res


@router.get("/{university_id}/programs", response_model=list[ProgramResponse])
def get_university_programs(
    university_id: int,
    search: str | None = Query(None, description="Search by program or department name"),
    q: str | None = Query(None, description="Alias for search"),
    department: str | None = Query(None, description="Filter by department"),
    degree: str | None = Query(None, description="Filter by degree level"),
    db: Session = Depends(get_db),
):
    """Return all programs offered by a university with optional department/program search."""
    stmt = select(Program).where(Program.university_id == university_id)
    search_term = (search or q or "").strip().lower()
    if search_term:
        stop_words = {
            "department",
            "departments",
            "dept",
            "school",
            "schools",
            "faculty",
            "faculties",
            "program",
            "programs",
            "degree",
            "degrees",
            "of",
            "and",
            "in",
            "the",
            "for",
            "at",
        }
        raw_tokens = search_term.split()
        meaningful = [t for t in raw_tokens if t not in stop_words]
        tokens_to_match = meaningful if meaningful else raw_tokens
        for t in tokens_to_match:
            norm = f"%{t}%"
            stmt = stmt.where(or_(Program.name.ilike(norm), Program.department.ilike(norm)))
    if department and department.strip():
        stmt = stmt.where(Program.department.ilike(f"%{department.strip()}%"))
    if degree and degree.strip():
        stmt = stmt.where(Program.degree_level.ilike(f"%{degree.strip()}%"))

    stmt = stmt.order_by(Program.department.asc(), Program.name.asc())
    programs = db.scalars(stmt).all()
    return programs


@router.get("/{university_id}/programs/{program_id}", response_model=ProgramResponse)
def get_university_program(university_id: int, program_id: int, db: Session = Depends(get_db)):
    """Return specific program details for a university."""
    program = db.scalar(
        select(Program).where(Program.id == program_id, Program.university_id == university_id)
    )
    if not program:
        raise HTTPException(status_code=404, detail="Program not found for this university.")
    return program


@router.post("/{university_id}/calculate-merit", response_model=MeritCalculationResponse)
def calculate_university_merit(
    university_id: int,
    request: MeritCalculationRequest,
    db: Session = Depends(get_db),
):
    """Dynamically compute admission merit based on the program's official formula."""
    program = db.scalar(
        select(Program).where(Program.id == request.program_id, Program.university_id == university_id)
    )

    if not program:
        raise HTTPException(
            status_code=404,
            detail="Program not found for this university.",
        )

    return calculate_merit(program, request.scores)


@router.post("/{university_id}/ask-ai", response_model=AskUniversityAIResponse)
def ask_university_ai(
    university_id: int,
    request: AskUniversityAIRequest,
    db: Session = Depends(get_db),
):
    """
    University-grounded AI decision support.
    Strictly uses verified TrustPK data and directs users to official sources.
    """
    university = db.scalar(select(University).where(University.id == university_id))

    if not university:
        raise HTTPException(status_code=404, detail="University not found.")

    return answer_question(university, request.question)
