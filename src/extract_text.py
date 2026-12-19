if __package__:
    from .config import SUPPORTED_EXTENSIONS
else:  # Direct script execution
    from config import SUPPORTED_EXTENSIONS
import re
from pathlib import Path
from pypdf import PdfReader
from docx import Document


class DocumentError(ValueError):
    """An input cannot be used for analysis."""


def pdf_page_text(page):
    """Return decoder output and a conservative spacing pass over positioned words."""
    if not hasattr(page, "get_contents"):
        raw = page.extract_text() or ""
        return raw, raw
    candidates = {}

    def positions(operator, operands, *_):
        if operator != b"TJ" or not operands or not isinstance(operands[0], list):
            return
        parts = operands[0]
        if not 3 <= len(parts) <= 39 or len(parts) % 2 == 0:
            return
        words = [w.decode("ascii") if isinstance(w, bytes) and w.isascii() else w for w in parts[::2]]
        # Some fonts encode even inter-word distances below the decoder's
        # space threshold. Require position AND a plausible lexical boundary.
        if (all(isinstance(w, str) and w and w.isascii() for w in words)
                and all(isinstance(v, (int, float)) and v <= -85 for v in parts[1::2])):
            def boundary(left, right):
                a, b = left.split(" ")[-1], right.split(" ")[0]
                if not re.search(r"[A-Za-z0-9]{3,}$|\),$", a):
                    return False
                if re.match(r"\([A-Z]{2,}\)|[A-Z][a-z]{4,}", b):
                    return len(a) >= 5 or a.endswith("),")
                return len(words) >= 3 and bool(re.match(r"(?:and\b|[A-Za-z]{5,})", b))

            if all(boundary(a, b) for a, b in zip(words, words[1:])):
                candidates.setdefault("".join(words), set()).add(" ".join(words))
                return
        if not all(isinstance(w, str) and re.fullmatch(r"[a-zA-Z]{3,}", w) for w in words):
            return
        if not all(isinstance(v, (int, float)) and v <= -100 for v in parts[1::2]):
            return
        # Avoid splitting isolated kerned fragments with no other evidence of a boundary.
        if len(words) == 2 and min(map(len, words)) < 5:
            return
        candidates.setdefault("".join(words), set()).add(" ".join(words))

    raw = page.extract_text(visitor_operand_before=positions) or ""
    spaced = raw
    for token, variants in candidates.items():
        if len(variants) == 1 and raw.count(token) == 1:
            spaced = re.sub(r"(?<!\w)" + re.escape(token) + r"(?!\w)", next(iter(variants)), spaced)
    return raw, spaced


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
            pdf_page_text(page)[1]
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