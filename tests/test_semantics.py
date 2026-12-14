import pytest

from src.config import AnalysisConfig
from src.match_classifier import classify_similarity
from src.semantic_matching import SemanticMatcher


@pytest.mark.parametrize("value, level", [
    (.34, "WEAK"), (.35, "WEAK"), (.39, "WEAK"), (.40, "MODERATE"),
    (.64, "MODERATE"), (.65, "STRONG"), (1., "STRONG")
])
def test_boundaries(value, level):
    assert classify_similarity(value) == level + " SEMANTIC MATCH"


@pytest.mark.parametrize("kwargs", [
    dict(model_name=" "), dict(top_k=0), dict(top_k=True), dict(top_k=1.5),
    dict(min_similarity=-1), dict(min_similarity=.41), dict(strong_match_threshold=1.1),
    dict(moderate_match_threshold=.65), dict(min_similarity=float("nan"))
])
def test_invalid(kwargs):
    with pytest.raises(ValueError):
        AnalysisConfig(**kwargs)


class Encoder:
    def encode(self, texts):
        return [{"job": [2, 0], "a": [0, 1], "b": [3, 4], "c": [1, 0]}[t]
                for t in texts]


def test_cosine_ranking():
    matcher = SemanticMatcher(model=Encoder())
    assert matcher.calculate_similarity(["job"], []) == []
    rows = matcher.calculate_similarity(["job"], ["a", {"evidence": "b", "source_title": "X"}, "c"])
    best, second = rows[0]["matches"]
    assert best["similarity_score"] == 1
    assert second["similarity_score"] == .6
    assert second["source_title"] == "X"
    assert matcher.calculate_similarity(["job"], ["a"])[0]["matches"] == []


def test_filter_before_rounding(monkeypatch):
    import numpy as np
    monkeypatch.setattr("src.semantic_matching.cosine_similarity",
                        lambda *_: np.array([[.34999, .35, .39, .4, .64]]))
    matcher = SemanticMatcher(model=Encoder(), config=AnalysisConfig(top_k=4))
    matches = matcher.calculate_similarity(["job"], ["a"]*5)[0]["matches"]
    assert [m["similarity_score"] for m in matches] == [.64, .4, .39, .35]
    assert matches[-1]["classification"] == "WEAK SEMANTIC MATCH"
