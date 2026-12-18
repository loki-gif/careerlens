"""Experimental, uncalibrated semantic settings."""
from dataclasses import dataclass

if __package__:
    from .rag_config import RagConfig
    from .scoring_config import ScoringPolicy
else:
    from rag_config import RagConfig
    from scoring_config import ScoringPolicy

MATCHING_MODES = ("semantic", "hybrid")
MODES = ("curated", "dynamic", "auto", "local", "hybrid")
MODEL_NAME = "all-MiniLM-L6-v2"
MIN_SIMILARITY = 0.35
MODERATE_MATCH_THRESHOLD = 0.40
STRONG_MATCH_THRESHOLD = 0.65
TOP_K = 3
SUPPORTED_EXTENSIONS = (".txt", ".pdf", ".docx")


@dataclass(frozen=True)
class AnalysisConfig:
    model_name: str = MODEL_NAME
    min_similarity: float = MIN_SIMILARITY
    moderate_match_threshold: float = MODERATE_MATCH_THRESHOLD
    strong_match_threshold: float = STRONG_MATCH_THRESHOLD
    top_k: int = TOP_K
    extraction_mode: str = "curated"

    matching_mode: str = "semantic"
    hybrid_min_similarity: float = 0.45

    scoring: bool = False
    scoring_policy: ScoringPolicy = ScoringPolicy()

    recommendations: RagConfig = RagConfig()
    allow_external_job: bool = False

    def __post_init__(self):
        if not isinstance(self.recommendations, RagConfig) or (self.recommendations.mode != "disabled" and not self.scoring):
            raise ValueError("Recommendations require scoring.")
        if type(self.scoring) is not bool or not isinstance(self.scoring_policy, ScoringPolicy):
            raise ValueError("Expected boolean scoring and a ScoringPolicy.")
        if self.scoring and self.matching_mode != "hybrid":
            raise ValueError("Scoring requires hybrid matching.")
        if self.matching_mode not in MATCHING_MODES:
            raise ValueError("Unknown matching mode.")
        if type(self.hybrid_min_similarity) not in (float, int) or not 0 <= self.hybrid_min_similarity <= 1:
            raise ValueError("Expected hybrid_min_similarity in [0, 1].")
        if type(self.allow_external_job) is not bool:
            raise ValueError("Expected explicit boolean job authorization.")
        if self.extraction_mode not in MODES:
            raise ValueError("Unknown extraction mode.")
        if not isinstance(self.model_name, str) or not self.model_name.strip():
            raise ValueError("Provide a nonempty model name.")
        if type(self.top_k) is not int or self.top_k < 1:
            raise ValueError("top_k must be a positive integer.")
        thresholds = (self.min_similarity, self.moderate_match_threshold,
                      self.strong_match_threshold)
        low, mid, high = thresholds
        if (any(type(t) not in (int, float) for t in thresholds)
                or not 0 <= low <= mid < high <= 1):
            raise ValueError("Expected 0 <= minimum <= moderate < strong <= 1.")


DEFAULT_CONFIG = AnalysisConfig()
