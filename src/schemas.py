from dataclasses import asdict, dataclass
from enum import Enum

from .config import AnalysisConfig


class Priority(str, Enum):
    REQUIRED = "REQUIRED"
    PREFERRED = "PREFERRED"
    UNSPECIFIED = "UNSPECIFIED"


@dataclass(frozen=True)
class JobRequirement:
    id: str
    text: str
    priority: Priority
    source_text: str | None = None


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


@dataclass
class AnalysisResult:
    results: list[RequirementResult]
    evidence: list[ResumeEvidence]
    metadata: AnalysisMetadata

    def to_dict(self) -> dict:
        return asdict(self)
