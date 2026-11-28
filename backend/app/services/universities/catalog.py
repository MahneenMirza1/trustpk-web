"""Public read side of the Universities module: directory search, filter options, detail and programmes."""

from fastapi import HTTPException, status
from sqlalchemy import String, cast, or_, select
from sqlalchemy.orm import Session

from app.models.program import Program
from app.models.university import University
from app.schemas.university import DepartmentProgramsResponse, ProgramResponse, UniversityDetailResponse
from app.services.universities.cards import build_card
from app.services.universities.search import matches_search_query

GENERAL_FACULTY = "General Faculty"  # department shown for programmes without one

# Filler words ignored in programme searches ("department of computer science" -> "computer science")
PROGRAM_STOP_WORDS = {
    "department", "departments", "dept", "school", "schools", "faculty", "faculties", "program", "programs",
    "degree", "degrees", "of", "and", "in", "the", "for", "at",
}

# Words in a recognition-status filter that select each group of HEC statuses
_NOT_RECOGNIZED_TERMS = ("not recognized", "unrecognized", "fake", "illegal")
_IN_PROCESS_TERMS = ("process", "review", "provisional")


def get_university(db: Session, university_id: int) -> University:
    university = db.get(University, university_id)
    if not university:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "University not found.")
    return university


def get_program(db: Session, university_id: int, program_id: int) -> Program:
    program = db.scalar(select(Program).where(Program.id == program_id, Program.university_id == university_id))
    if not program:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Program not found for this university.")
    return program


def _recognition_filter(stmt, value: str):
    """'not recognized' / 'in process' / 'recognized' (matched loosely, as users type it)."""
    status_col = University.hec_recognition_status
    value = value.strip().lower()
    if any(term in value for term in ("not", "unrecog", "fake", "illegal")):
        return stmt.where(or_(*(status_col.ilike(f"%{t}%") for t in _NOT_RECOGNIZED_TERMS)))
    if any(term in value for term in _IN_PROCESS_TERMS):
        return stmt.where(or_(*(status_col.ilike(f"%{t}%") for t in _IN_PROCESS_TERMS)))
    if "recog" in value:
        return stmt.where(status_col.ilike("%recognized%"),
                          *(~status_col.ilike(f"%{t}%") for t in ("not", "unrecognized", "fake", "illegal")))
    return stmt


def search_universities(db: Session, *, search: str, province: str | None, city: str | None, sector: str | None,
                        degree: str | None, recognition: str | None) -> list:
    """University cards matching the filters. `search` understands acronyms (NUST, UET) and programme names."""
    stmt = select(University).order_by(University.name.asc())
    if province and province.strip():
        stmt = stmt.where(University.province.ilike(f"%{province.strip()}%"))
    if city and city.strip():
        stmt = stmt.where(University.city.ilike(f"%{city.strip()}%"))
    if sector and sector.strip():
        # Cast the PostgreSQL enum 'university_sector' to text; ILIKE is not defined on the enum.
        stmt = stmt.where(cast(University.sector, String).ilike(f"%{sector.strip().lower()}%"))
    if recognition and recognition.strip():
        stmt = _recognition_filter(stmt, recognition)

    degree = degree.strip().lower() if degree and degree.strip() else None
    search = search.strip()
    cards = []
    for u in db.scalars(stmt).all():
        if degree and not any(degree == p.degree_level.lower() or degree in p.name.lower() for p in u.programs):
            continue
        if search and not matches_search_query(u, search):
            continue
        cards.append(build_card(u))
    return cards


def filter_options(db: Session) -> dict[str, list[str]]:
    universities = db.scalars(select(University)).all()
    return {
        "provinces": sorted({u.province for u in universities if u.province}),
        "cities": sorted({u.city for u in universities if u.city}),
        "sectors": ["public", "private"],
        "degrees": ["BS", "MS", "PhD"],
        "statuses": ["Recognized", "Not Recognized", "In Process"],
    }


def university_detail(db: Session, university_id: int) -> UniversityDetailResponse:
    """Full profile, with programmes grouped by department (alphabetical)."""
    university = get_university(db, university_id)
    by_department: dict[str, list[Program]] = {}
    for p in university.programs:
        by_department.setdefault(p.department or GENERAL_FACULTY, []).append(p)

    detail = UniversityDetailResponse.model_validate(university)
    detail.departments = [
        DepartmentProgramsResponse(department=name, programs_count=len(programs),
                                   programs=[ProgramResponse.model_validate(p) for p in programs])
        for name, programs in sorted(by_department.items())
    ]
    return detail


def search_programs(db: Session, university_id: int, search: str, department: str | None,
                    degree: str | None) -> list[Program]:
    """A university's programmes; every meaningful search word must appear in the name or department."""
    stmt = select(Program).where(Program.university_id == university_id)
    words = search.strip().lower().split()
    for word in [w for w in words if w not in PROGRAM_STOP_WORDS] or words:
        stmt = stmt.where(or_(Program.name.ilike(f"%{word}%"), Program.department.ilike(f"%{word}%")))
    if department and department.strip():
        stmt = stmt.where(Program.department.ilike(f"%{department.strip()}%"))
    if degree and degree.strip():
        stmt = stmt.where(Program.degree_level.ilike(f"%{degree.strip()}%"))
    return list(db.scalars(stmt.order_by(Program.department.asc(), Program.name.asc())).all())
