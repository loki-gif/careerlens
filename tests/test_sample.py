import os
from pathlib import Path

import pytest

from src.analysis_service import analyze_documents


@pytest.mark.integration
@pytest.mark.skipif(os.getenv("CAREERLENS_INTEGRATION") != "1", reason="opt-in real model")
def test_sample_regression():
    root = Path(__file__).resolve().parents[1] / "data"
    result = analyze_documents(root / "sample_resumes/ai_ml.pdf",
                               root / "sample_job_descriptions/sample_job.txt")
    assert result.metadata.evidence_count == 43
    assert result.metadata.unique_evidence_count == 42
    assert [g.requirement.priority.value for g in result.results] == ["REQUIRED"]*9 + ["PREFERRED"]
    expected = {
        "python": [(0, .6236, "M"), (28, .4456, "M"), (13, .4152, "M")],
        "sql": [(0, .5654, "M"), (28, .3629, "W")],
        "tableau": [], "power bi": [],
        "data analysis": [(26, .5496, "M"), (23, .528, "M"), (4, .5039, "M")],
        "data cleaning": [(26, .6534, "S"), (4, .4945, "M"), (23, .3998, "W")],
        "exploratory data analysis": [(26, .7244, "S"), (23, .6716, "S"), (4, .4816, "M")],
        "communication": [], "problem solving": [],
        "machine learning": [(27, .5439, "M"), (1, .5386, "M"), (20, .4954, "M")],
    }
    texts = [item.evidence for item in result.evidence]
    actual = {g.requirement.text: [
        (texts.index(m.evidence), m.similarity_score, m.classification[0])
        for m in g.matches] for g in result.results}
    assert actual == expected
