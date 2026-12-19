from scripts.evaluate831 import parse
from src.structured_evidence import reconstruct_lines
from src.text_cleaning import clean_text
from src.evidence_attribution import parse_project_and_experience


def test_positioned_pages(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.evaluate831.ROOT", tmp_path)
    text, result = parse("fixture")
    assert result == dict(tokens=13, spaces=5, wraps=4, skills=3, prose=2, titles=8,
                          records=16, duplicates=0)
    assert "Kafka-compatible" in text


def test_boundaries():
    raw = "Skills\nTools: Git,\nStorage: Redis\nData\nNetworking\nProjects"
    assert reconstruct_lines(raw) == raw
    assert clean_text("Event-\ndriven C# PostgreSQL Node.js Custom-Name") == "Event-driven C# PostgreSQL Node.js Custom-Name"
    entries = parse_project_and_experience(
        "Projects\nCloud Tower\n- Built dashboards\nSecond AI\nInternship Project\n- Tested deployments.",
        include_training=True)
    assert [r["title"] for r in entries] == ["Cloud Tower", "Second AI"]
    assert entries[-1]["subtitle"] == "Internship Project"
