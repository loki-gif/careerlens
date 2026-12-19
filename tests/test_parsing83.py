import pytest
from scripts.evaluate83 import RAW, EXPECTED
from src.evaluate_documents import write_file
from src.extract_text import extract_text
from src.text_cleaning import clean_text
from src.structured_evidence import extract_structured_evidence


@pytest.mark.parametrize("ext", ["pdf", "docx", "txt"])
def test_round_trip(tmp_path, ext):
    path = tmp_path / ("test." + ext)
    write_file(path, RAW)
    rows = extract_structured_evidence(clean_text(extract_text(path)), include_short=True)
    assert [r["evidence"] for r in rows] == EXPECTED
    assert {r["source_title"] for r in rows[4:8]} == {"Event Relay"}
    assert rows[-1]["source_title"] == "Support associate"


def test_boundaries():
    raw = "Projects\nDashboard\nEvent: Demo\n- Built SQL services\n- tested dashboards\nPage 1 of 2\nNew Lab\n- Used Java."
    rows = extract_structured_evidence(raw, include_short=True)
    assert [r["source_title"] for r in rows] == ["Dashboard","Dashboard","New Lab"]
    assert rows[1]["evidence"] == "tested dashboards"


def test_compounds():
    assert clean_text("Kafka-\ncompatible client-\nserver back-\nend event-\ndriven") == (
        "Kafka-compatible client-server back-end event-driven")
