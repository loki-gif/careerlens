import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.analysis_service import AnalysisError, DocumentError, analyze_documents, analyze_texts
from src.cli import main
from src.config import AnalysisConfig
from src.semantic_matching import ModelLoadError, _load_model

RESUME = """Projects
Forecast
- Built Python models.
- Built Python models.
Work Experience
Engineer
- Built Python models."""
JOB = "Required: Python\nPreferred: SQL"


class Fake:
    def encode(self, texts):
        return [[3, 4] if t == "python" else [0, 1] if t == "sql" else [1, 0]
                for t in texts]


@pytest.fixture
def loader(monkeypatch):
    _load_model.cache_clear()
    factory = Mock(return_value=Fake())
    monkeypatch.setitem(sys.modules, "sentence_transformers",
                        SimpleNamespace(SentenceTransformer=factory))
    yield factory
    _load_model.cache_clear()


def test_sources_and_json():
    result = analyze_texts(RESUME, JOB, model=Fake())
    assert result.metadata.evidence_count == 3
    assert result.metadata.unique_evidence_count == 2
    python, sql = json.loads(json.dumps(result.to_dict()))["results"]
    assert python["requirement"]["priority"] == "REQUIRED"
    assert {(m["source_type"], m["source_title"]) for m in python["matches"]} == {
        ("PROJECT", "Forecast"), ("EXPERIENCE", "Engineer")}
    assert sql["matches"] == []


def test_overrides():
    cfg = AnalysisConfig(top_k=1, strong_match_threshold=.55, model_name="test")
    result = analyze_texts(RESUME, JOB, config=cfg, model=Fake())
    assert result.metadata.config == cfg
    assert result.metadata.match_count == 1
    assert result.results[0].matches[0].classification == "STRONG SEMANTIC MATCH"


def test_lifecycle(loader):
    assert analyze_texts("Skills", JOB).metadata.warnings
    assert analyze_texts(RESUME, "Gardening").metadata.warnings
    loader.assert_not_called()
    for _ in range(2):
        analyze_texts(RESUME, JOB)
    loader.assert_called_once_with("all-MiniLM-L6-v2")
    analyze_texts(RESUME, JOB, config=AnalysisConfig(model_name="other"))
    assert loader.call_count == 2


def test_failures(loader):
    loader.side_effect = OSError("private")
    with pytest.raises(ModelLoadError, match="Cannot load"):
        analyze_texts(RESUME, JOB)
    with pytest.raises(AnalysisError, match="semantic matching") as error:
        analyze_texts(RESUME, JOB, model=object())
    assert isinstance(error.value.__cause__, AttributeError)


@pytest.mark.parametrize("resume, job", [(" ", JOB), (RESUME, "")])
def test_empty(resume, job):
    with pytest.raises(DocumentError):
        analyze_texts(resume, job)


def test_cli_and_files(tmp_path, capsys, loader, monkeypatch):
    # Compare complete payloads across three independent runs with a fixed clock.
    monkeypatch.setattr("src.extraction.perf_counter", lambda: 1.0)
    resume, job, output = [tmp_path / name for name in ("resume.txt", "job.txt", "out.json")]
    resume.write_text(RESUME)
    job.write_text(JOB)
    args = ["--resume", str(resume), "--job", str(job)]
    expected = analyze_documents(resume, job).to_dict()
    assert main(args) == 0
    text = capsys.readouterr().out
    for part in ("REQUIRED", "PREFERRED", "UNSPECIFIED", "Forecast", "Engineer",
                 "0.6000", "MODERATE", "No evidence retrieved under the current configuration"):
        assert part in text
    args += ["--format", "json"]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out) == expected
    assert main(args + ["--output", str(output)]) == 0
    assert json.loads(output.read_text()) == expected
    assert main(args + ["--output", str(resume)]) == 1
    assert resume.read_text() == RESUME


def test_cli_error(tmp_path, capsys):
    assert main(["--resume", str(tmp_path / "private.txt"), "--job", "job"]) == 1
    assert "private" not in capsys.readouterr().err
