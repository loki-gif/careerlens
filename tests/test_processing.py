from docx import Document
from pypdf import PdfWriter
import pytest

from src.analysis_service import analyze_documents, DocumentError
from src.extract_text import extract_text
from src.requirement_extraction import extract_requirements
from src.text_cleaning import clean_text
from src.evidence_extraction import split_into_sentences
from src.structured_evidence import extract_structured_evidence


def test_docx(tmp_path):
    path = tmp_path / "sample.DOCX"
    document = Document()
    document.add_paragraph("SQL")
    document.add_paragraph("Python")
    document.save(path)
    assert extract_text(path) == "SQL\nPython"


def test_blank_pdf(tmp_path):
    path = tmp_path / "blank.pdf"
    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    writer.write(path)
    with pytest.raises(DocumentError, match="No readable text"):
        extract_text(path)


def test_pdf_pages(monkeypatch, tmp_path):
    from types import SimpleNamespace
    path = tmp_path / "sample.pdf"
    path.touch()
    pages = [SimpleNamespace(extract_text=lambda: "SQL"),
             SimpleNamespace(extract_text=lambda: "Python")]
    monkeypatch.setattr("src.extract_text.PdfReader", lambda _: SimpleNamespace(pages=pages))
    assert extract_text(path) == "SQL\nPython"


@pytest.mark.parametrize("filename, message", [
    ("missing.txt", "not found"), ("empty.txt", "No readable"),
    ("image.png", "Supported formats"), ("broken.docx", "Cannot read")
])
def test_invalid_documents(tmp_path, filename, message):
    path = tmp_path / filename
    if filename != "missing.txt":
        path.write_text("  ")
    with pytest.raises(DocumentError, match=message):
        analyze_documents(path, path)


def test_wrap():
    text = clean_text("Built prioriti-\r\nzation models\r\n for demand .")
    assert split_into_sentences(text) == ["Built prioritization models for demand."]


def test_categories():
    assert extract_requirements("Required: PYTHON python\nPreferred: SQL SQL") == (
        ["python"], ["sql"], [])
    assert extract_requirements("Uses machine-learning and Python") == (
        [], [], ["python", "machine learning"])


@pytest.mark.parametrize("contact", ["Email me at test@example.org", "Call me at 1234567890",
                                     "Visit my page https://example.org"])
def test_sections(contact):
    items = extract_structured_evidence(contact + "\nTechnical Skills:\nPython and SQL")
    assert [(i["section"], i["evidence"]) for i in items] == [("skills", "Python and SQL")]
