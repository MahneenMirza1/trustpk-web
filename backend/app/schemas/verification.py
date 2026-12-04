"""Request and response models for hybrid verification."""

from pydantic import BaseModel, Field


class VerifyRequest(BaseModel):
    kind: str = Field(pattern="^(news|website|scheme)$")
    text: str = ""
    url: str = ""


class EvidenceItem(BaseModel):
    title: str
    url: str
    snippet: str
    score: float
    origin: str
    source_name: str


class OfficialLink(BaseModel):
    name: str
    url: str


class DomainReport(BaseModel):
    host: str = ""
    registered_domain: str = ""
    trusted: bool = False
    trusted_name: str = ""
    lookalike_of: str = ""
    spoof_of: str = ""
    official_name: str = ""
    risk: float = 0.0
    signals: list[str] = []


class VerifyResponse(BaseModel):
    verdict: str
    confidence: float
    summary: str
    evidence: list[EvidenceItem]
    official_links: list[OfficialLink]
    domain: DomainReport
    steps: list[str]
    methods: dict[str, str]
