from app.models.accreditation import Accreditation
from app.models.government_job import GovernmentJob, JobSyncLog
from app.models.government_scheme import (
    GovernmentScheme,
    SchemeChangeLog,
    SchemeReviewItem,
    SchemeSyncLog,
)
from app.models.policy_and_merit import (
    AdmissionPolicy,
    HistoricalMerit,
    VerificationRecord,
)
from app.models.program import Program
from app.models.scholarship import (
    Scholarship,
    ScholarshipCandidate,
    ScholarshipChangeLog,
    ScholarshipReviewItem,
    ScholarshipSyncLog,
)
from app.models.university import University
from app.models.user import User
from app.models.verification import KnowledgeChunk, TrustedSource, VerificationCheck

__all__ = [
    "University",
    "Program",
    "Accreditation",
    "AdmissionPolicy",
    "HistoricalMerit",
    "VerificationRecord",
    "GovernmentJob",
    "JobSyncLog",
    "GovernmentScheme",
    "SchemeChangeLog",
    "SchemeReviewItem",
    "SchemeSyncLog",
    "Scholarship",
    "ScholarshipCandidate",
    "ScholarshipChangeLog",
    "ScholarshipReviewItem",
    "ScholarshipSyncLog",
    "User",
    "TrustedSource",
    "KnowledgeChunk",
    "VerificationCheck",
]