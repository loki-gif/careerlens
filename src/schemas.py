from dataclasses import asdict, dataclass, field
from enum import Enum

from .config import AnalysisConfig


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


@dataclass
class RequirementResult:
    requirement: JobRequirement
    matches: list[SemanticMatch]


@dataclass
class AnalysisMetadata:
    config: AnalysisConfig
    requirement_count: int
    evidence_count: int
    unique_evidence_count: int
    match_count: int
    warnings: list[str]
    extraction: Extraction | None = None


@dataclass
class AnalysisResult:
    results: list[RequirementResult]
    evidence: list[ResumeEvidence]
    metadata: AnalysisMetadata

    def to_dict(self) -> dict:
        data = asdict(self)
        for row in data["results"]:
            for key in ("skills", "sources"):
                row["requirement"][key] = list(row["requirement"][key])
        return data
