"""Typed API projections of existing domain dataclasses."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictBool
from src.schemas import (AlignmentScore, AnalysisMetadata, RequirementResult, EvidenceAssessment,
                         ResumeEvidence, QualificationAssessment)
from .review import Review, Suggestion
from src.rag_schemas import Recommendation
from src.knowledge_base import Chunk


class Versioned(BaseModel):
    api_version: Literal["v1"] = "v1"


class Health(Versioned):
    status: Literal["ok"] = "ok"
    application_version: str


class Configuration(Versioned):
    supported_formats: list[str]
    max_file_bytes: int
    max_resume_chars: int
    max_job_chars: int
    ttl_seconds: int
    taxonomy_version: str | None
    taxonomy_available: bool
    enrichment_available: bool
    extraction_modes: list[str]
    recommendation_modes: list[str]
    external_extraction_configured: bool
    external_recommendations_configured: bool
    default_extraction: str = "curated"
    default_matching: str = "hybrid"
    scoring: bool = True
    default_recommendations: str = "disabled"
    scoring_policy: str
    embedding_model: str
    privacy: str
    provider_authentication: str = "unverified"
    provider_reachability: str = "unverified"
    extraction_model: str | None = None
    strict_schema_support: str = "unverified"


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str
    retryable: bool
    diagnostics: list[dict[str, int | str | float | bool]] | None = None


class Problem(BaseModel):
    error: ErrorDetail


class UploadOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    extraction_mode: Literal["curated", "dynamic", "auto", "local", "hybrid"] = "curated"
    allow_external_job: Literal["true", "false"] = "false"


class Generate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["rule-based", "auto", "rag"] = "rule-based"
    allow_external_resume_context: StrictBool = False
    preview_token: str | None = None


class Reference(BaseModel):
    id: str
    quality: str
    section: str
    text: str


class Advice(BaseModel):
    id: str
    content: str


class Context(BaseModel):
    model_config = ConfigDict(extra="forbid")
    requirement_id: str
    requirement: str
    priority: str
    relationship: str
    focus: str
    category: str
    gap: str
    gap_category: str
    constraints: list[dict[str, str]]
    evidence: list[Reference]
    scope: str
    guidance: list[Advice]
    instruction: str
    eligible_highlight_ids: list[str]
    member_assessments: list[dict[str, str]] | None = None


class Preview(Versioned):
    revision: int = 0
    analysis_id: str
    provider: str
    model: str
    contexts: list[Context]
    preview_token: str
    warnings: list[str]
    excluded: str


class Decision(BaseModel):
    requirement_id: str
    mode: str
    status: str
    code: str | None
    category_agrees: bool | None = None


class Abstention(BaseModel):
    requirement_id: str | None
    reason: str
    category: str
    code: str


class Retrieval(BaseModel):
    requirement_id: str
    evidence: list[str]
    guidance: list[str]
    characters: int
    evidence_count: int
    guidance_count: int


class Recommendations(Versioned):
    revision: int = 0
    model_config = ConfigDict(from_attributes=True)
    analysis_id: str
    requested_mode: str
    actual_mode: str
    extraction_method: str
    warnings: list[str]
    provider: str | None
    model: str | None
    fallback: bool
    fallback_reason: str | None
    recommendations: list[Recommendation]
    abstentions: list[Abstention]
    decisions: list[Decision]
    retrieval: list[Retrieval]
    guidance_sources: dict[str, Chunk]
    original_requests: int
    correction_requests: int
    requests: int
    retries: int
    deferrals: int
    usage: dict[str, int]
    retrieval_ms: float
    generation_ms: float


class EvidenceRecord(BaseModel):
    evidence_id: str
    statement: ResumeEvidence


class Link(BaseModel):
    requirement_id: str
    member: str
    assessment: EvidenceAssessment
    constraints: list[QualificationAssessment]


class EvidenceView(Versioned, EvidenceRecord):
    analysis_id: str
    links: list[Link]


class Guidance(Versioned):
    guidance: Chunk


class Suggestions(Versioned):
    items: list[Suggestion]


class Analysis(Versioned):
    review: Review | None = None
    analysis_id: str
    scope: str = "Evidence alignment over extracted requirements only. Extraction completeness is unknown."
    metadata: AnalysisMetadata
    results: list[RequirementResult]
    evidence: list[EvidenceRecord]
    alignment: AlignmentScore
    recommendations: Recommendations | None = None
