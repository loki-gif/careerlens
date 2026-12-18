from dataclasses import asdict, dataclass, field
from enum import Enum

from .rag_schemas import RecommendationReport
from .config import AnalysisConfig, ScoringPolicy


class Priority(str, Enum):
    REQUIRED = "REQUIRED"
    PREFERRED = "PREFERRED"
    UNSPECIFIED = "UNSPECIFIED"


@dataclass(frozen=True)
class Source:
    text: str
    start: int
    end: int
    priority: Priority


CATEGORIES = ("TECHNICAL_SKILL", "TOOL_OR_PLATFORM", "SOFT_SKILL", "EXPERIENCE",
              "EDUCATION", "CERTIFICATION", "DOMAIN_KNOWLEDGE", "RESPONSIBILITY", "OTHER")
RELATIONS = ("SINGLE", "ANY_OF", "ALL_OF")


@dataclass(frozen=True)
class Mention:
    concept_id: str
    label: str
    surface: str
    start: int
    end: int
    category: str
    ambiguous: bool = False


@dataclass
class Statement:
    line: int
    section: str
    source: Source
    decision: str = "review"
    reason: str = ""
    mentions: list[Mention] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)
    cues: list[Source] = field(default_factory=list)
    selected: bool = False
    plan: str = "local only"


@dataclass
class LocalScope:
    version: str
    fingerprint: str
    statements: list[Statement] = field(default_factory=list)
    detected: int = 0
    local_groups: int = 0
    enriched: int = 0
    conflicts: list[str] = field(default_factory=list)
    local_ms: float = 0
    planning_ms: float = 0
    provider_ms: float = 0
    enrichment: str = "disabled"
    reconciliation_ms: float = 0


@dataclass(frozen=True)
class JobRequirement:
    id: str
    text: str
    priority: Priority
    source_text: str | None = None
    category: str = "OTHER"
    duration: str | None = None
    proficiency: str | None = None
    skills: tuple[str, ...] = ()
    relationship: str = "SINGLE"
    method: str = "curated"
    sources: tuple[Source, ...] = ()
    limitation: str | None = None


@dataclass
class Extraction:
    requested_mode: str
    method: str = "curated"
    provider: str | None = None
    model: str | None = None
    fallback: bool = False
    fallback_reason: str | None = None
    warnings: list[str] = field(default_factory=list)
    by_priority: dict[str, int] = field(default_factory=dict)
    by_category: dict[str, int] = field(default_factory=dict)
    elapsed_ms: float = 0
    status: str = "LIMITED_VOCABULARY"
    inadequate: bool = False
    accepted: int = 0
    rejected: int = 0
    duplicates: int = 0
    sections: dict[str, str] = field(default_factory=dict)
    uncovered_lines: list[int] = field(default_factory=list)
    chunks: int = 0
    requests: int = 0
    corrective: int = 0
    initial_accepted: int = 0
    initial_uncovered: list[int] = field(default_factory=list)
    recovered_lines: list[int] = field(default_factory=list)
    recovered: int = 0
    remaining_rejected: int = 0
    category_conflicts: int = 0
    semantic_requests: int = 0
    omission_requests: int = 0
    rejected_lines: list[int] = field(default_factory=list)
    planned_processed: bool = False
    local: LocalScope | None = None
    retries: int = 0
    deferrals: int = 0
    usage: dict[str, int] = field(default_factory=dict)
    diagnostics: list[dict[str, int | str | float | bool]] = field(default_factory=list)


@dataclass(frozen=True)
class ResumeEvidence:
    evidence: str
    section: str
    source_type: str | None
    source_title: str | None


@dataclass(frozen=True)
class SemanticMatch(ResumeEvidence):
    similarity_score: float
    classification: str


@dataclass(frozen=True)
class TermHit:
    start: int
    end: int
    text: str
    alias: bool


@dataclass(frozen=True)
class EvidenceAssessment:
    quality: str
    reason: str
    explanation: str


@dataclass
class EvidenceCandidate:
    # E1 denotes the first record in AnalysisResult.evidence.
    evidence_id: str
    method: str
    similarity: float
    hits: list[TermHit]
    assessment: EvidenceAssessment
    explanation: str


@dataclass
class QualificationAssessment:
    kind: str
    required: str
    status: str
    evidence_id: str | None = None
    observed: str | None = None


@dataclass
class MemberMatchResult:
    text: str
    candidates: list[EvidenceCandidate]
    evidence_quality: str
    constraints: list[QualificationAssessment]
    outcome: str
    explanation: str


@dataclass
class RequirementResult:
    requirement: JobRequirement
    matches: list[SemanticMatch]
    members: list[MemberMatchResult] = field(default_factory=list)
    outcome: str | None = None
    explanation: str | None = None


@dataclass
class AnalysisMetadata:
    config: AnalysisConfig
    requirement_count: int
    evidence_count: int
    unique_evidence_count: int
    match_count: int
    warnings: list[str]
    extraction: Extraction | None = None
    matching_mode: str = "semantic"


@dataclass
class MemberScore:
    text: str
    outcome: str
    quality: str
    evidence_score: float
    evidence_ids: list[str]
    supporting_ids: list[str]
    constraints: list[QualificationAssessment]
    constraint_status: str
    lower: float
    upper: float
    reasons: list[str]
    explanation: str


@dataclass
class RequirementScore:
    requirement_ids: list[str]
    text: str
    priority: Priority
    relationship: str
    members: list[MemberScore]
    outcome: str
    weight: float
    lower: float
    upper: float
    weighted_lower: float
    weighted_upper: float
    score: float | None
    limitation: str | None


@dataclass
class GapRecord:
    requirement_id: str
    text: str
    priority: Priority
    relationship: str
    member: str | None
    category: str
    explanation: str
    evidence_ids: list[str]
    constraints: list[QualificationAssessment]
    action: str
    group_headroom: float


@dataclass
class AlignmentScore:
    policy_version: str
    policy: ScoringPolicy
    assessable_alignment: float | None
    lower: float | None
    upper: float | None
    coverage: float | None
    coverage_by_priority: dict[str, float | None]
    requirement_count: int
    counts: dict[str, int]
    total_weight: float
    assessable_weight: float
    unresolved_weight: float
    contributions: list[RequirementScore]
    gaps: list[GapRecord]
    warnings: list[str]


@dataclass
class AnalysisResult:
    results: list[RequirementResult]
    evidence: list[ResumeEvidence]
    metadata: AnalysisMetadata
    alignment: AlignmentScore | None = None
    recommendations: RecommendationReport | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        if self.recommendations is None:
            del data["recommendations"]
            del data["metadata"]["config"]["recommendations"]
        if self.alignment is None:
            del data["alignment"]
        if not self.metadata.config.scoring:
            for key in ("scoring", "scoring_policy"):
                del data["metadata"]["config"][key]
        for row in data["results"]:
            for key in ("skills", "sources"):
                row["requirement"][key] = list(row["requirement"][key])
        return data
