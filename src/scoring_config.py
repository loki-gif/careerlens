"""Product policy, independent of model and retrieval settings."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ScoringPolicy:
    required: float = 3
    preferred: float = 1
    unspecified: float = 1.5
    contextual: float = .5
    mention_only: float = .25
    learning_or_familiarity: float = .1

    def __post_init__(self):
        for name, value in vars(self).items():
            if type(value) not in (int, float):
                raise ValueError(f"Invalid numeric policy value for {name}")
            if name in ("required", "preferred", "unspecified"):
                if not 1e-6 <= value <= 1e6:
                    raise ValueError("Priority weights must be between 1e-6 and 1e6.")
            elif not 0 <= value < 1:
                raise ValueError("Partial evidence credit must be in [0,1).")

    def credit(self, quality):
        return {"DEMONSTRATED": 1., "CONTEXTUAL": self.contextual,
                "MENTION_ONLY": self.mention_only,
                "LEARNING_OR_FAMILIARITY": self.learning_or_familiarity,
                "NEGATED": 0., "INSUFFICIENT": 0.}[quality]
