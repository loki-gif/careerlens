from dataclasses import dataclass, field


@dataclass
class Recommendation:
    id: str
    requirement_id: str
    gap_id: str | None
    category: str
    priority: str
    title: str
    explanation: str
    suggested_action: str
    suggested_bullet: str | None
    evidence_refs: list[str]
    guidance_refs: list[str]
    limitations: list[str]
    requires_confirmation: bool
    validation: str
    mode: str


@dataclass
class RecommendationReport:
    requested_mode: str
    actual_mode: str
    extraction_method: str
    warnings: list[str]
    provider: str | None = None
    model: str | None = None
    fallback_reason: str | None = None
    fallback: bool = False
    recommendations: list[Recommendation] = field(default_factory=list)
    abstentions: list[dict] = field(default_factory=list)
    retrieval: list[dict] = field(default_factory=list)
    guidance_sources: dict = field(default_factory=dict)
    decisions: list[dict] = field(default_factory=list)
    original_requests: int = 0
    correction_requests: int = 0
    requests: int = 0
    retries: int = 0
    deferrals: int = 0
    usage: dict = field(default_factory=dict)
    retrieval_ms: float = 0
    generation_ms: float = 0
