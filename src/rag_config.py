"""Opt-in controls, separate from job extraction permissions."""
from dataclasses import dataclass

MODES = ("disabled", "rule-based", "rag", "auto")


@dataclass(frozen=True)
class RagConfig:
    mode: str = "disabled"
    allow_external_resume_context: bool = False
    max_recommendations: int = 5
    guidance_k: int = 3
    evidence_k: int = 5
    chunk_chars: int = 500
    context_chars: int = 4000
    minimum: float = .32
    timeout: int = 20
    retries: int = 2

    def __post_init__(self):
        if self.mode not in MODES or type(self.allow_external_resume_context) is not bool:
            raise ValueError("Invalid recommendation mode or consent.")
        for field, lo, hi in (("max_recommendations", 1, 20), ("guidance_k", 1, 10),
                              ("evidence_k", 1, 10), ("chunk_chars", 180, 2000),
                              ("context_chars", 300, 16000), ("timeout", 1, 60), ("retries", 0, 3)):
            value = getattr(self, field)
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError(f"Invalid {field}")
        if type(self.minimum) not in (int, float) or not 0 <= self.minimum <= 1:
            raise ValueError("Invalid relevance threshold.")
