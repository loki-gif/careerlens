if __package__:
    from .config import SUPPORTED_EXTENSIONS
else:  # Direct script execution
    from config import SUPPORTED_EXTENSIONS
from pathlib import Path
from pypdf import PdfReader
from docx import Document


class DocumentError(ValueError):
    """An input cannot be used for analysis."""


def extract_text(file_path):
    """Extract text from TXT, PDF, or DOCX files."""
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    suffix = file_path.suffix.lower()

    if suffix not in SUPPORTED_EXTENSIONS:
        raise DocumentError("Supported formats are " + ", ".join(SUPPORTED_EXTENSIONS))
    if suffix == ".txt":
        text = file_path.read_text(encoding="utf-8")

    elif suffix == ".pdf":
        reader = PdfReader(str(file_path))
        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    else:
        document = Document(str(file_path))
        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

    if not text.strip():
        raise DocumentError(
            "No readable text was found. The document may be scanned or image-based."
        )

    return text


if __name__ == "__main__":
    resume_path = "data/sample_resumes/sample_resume.txt"
    job_path = "data/sample_job_descriptions/sample_job.txt"

    resume_text = extract_text(resume_path)
    job_text = extract_text(job_path)

    print("===== RESUME TEXT =====")
    print(resume_text)

    print("\n===== JOB DESCRIPTION =====")
    print(job_text)