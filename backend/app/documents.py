"""Validate uploaded containers before handing generated temporary paths to the engine."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import re

from pypdf import PdfReader
from starlette.datastructures import UploadFile

from src.config import SUPPORTED_EXTENSIONS
from src.extract_text import DocumentError, extract_text, pdf_page_text
from .errors import Failure


def checked_text(text, limit):
    if len(text) > limit:
        raise Failure(413, "TEXT_TOO_LONG", "Shorten the extracted text.")
    if not text.strip() or re.search(r"[\x00-\x08\x0b\x0e-\x1f]", text):
        raise Failure(422, "INVALID_TEXT", "Supply nonempty readable text.")
    return text


def check_archive(path, settings):
    with ZipFile(path) as archive:
        items = archive.infolist()
        names = {entry.filename for entry in items}
        if (len(items) > settings.archive_entries
                or sum(e.file_size for e in items) > settings.expanded_bytes
                or any(e.file_size > settings.compression_ratio * max(e.compress_size, 1) for e in items)):
            raise Failure(413, "ARCHIVE_LIMIT", "Reduce DOCX size or embedded objects.")
        if len(items) != len(names) or not {"word/document.xml", "[Content_Types].xml", "_rels/.rels"} <= names:
            raise ValueError
        for e in items:
            if (e.flag_bits & 1 or e.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                    or e.filename.startswith("/") or "\\" in e.filename or ".." in e.filename.split("/")
                    or ":" in e.filename or e.filename.lower().endswith("vbaproject.bin")):
                raise ValueError
            if e.filename.lower().endswith((".xml", ".rels")):
                xml = archive.read(e).replace(b"\0", b"").lower()
                if b"<!doctype" in xml or b"<!entity" in xml:
                    raise ValueError
        if archive.testzip():
            raise ValueError


def document(upload, limit, settings):
    if not isinstance(upload, UploadFile):
        raise Failure(422, "FILE_REQUIRED", "Supply a document upload.")
    name = upload.filename or ""
    if not name or len(name) > 240 or re.search(r"[\\/:\x00-\x1f]|\.\.", name):
        raise Failure(400, "INVALID_FILENAME", "Use a simple filename without directories.")
    suffix = Path(name).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise Failure(415, "UNSUPPORTED_FORMAT", "Use a PDF, DOCX or UTF-8 TXT file.")
    data = upload.file.read(settings.file_bytes+1)
    if len(data) > settings.file_bytes:
        raise Failure(413, "FILE_TOO_LARGE", "Reduce the document size.")
    if not data:
        raise Failure(422, "EMPTY_DOCUMENT", "Supply a nonempty document.")
    with TemporaryDirectory(prefix="career-") as folder:
        path = Path(folder) / ("input" + suffix)
        path.write_bytes(data)
        try:
            if suffix == ".docx":
                if not data.startswith(b"PK\x03\x04"):
                    raise ValueError
                check_archive(path, settings)
            elif suffix == ".pdf":
                if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-2048:]:
                    raise ValueError
                with path.open("rb") as stream:
                    reader = PdfReader(stream, strict=True)
                    if reader.is_encrypted:
                        raise Failure(422, "ENCRYPTED_PDF", "Remove PDF encryption before uploading.")
                    if len(reader.pages) > settings.pdf_pages:
                        raise Failure(413, "PAGE_LIMIT", f"Use at most {settings.pdf_pages} PDF pages.")
                    pages = []
                    remaining = limit
                    budget = settings.pdf_stream_bytes
                    for page in reader.pages:
                        contents = page.get_contents()
                        if contents is not None:
                            budget -= len(contents.get_data())
                            if budget < 0:
                                raise Failure(413, "PDF_EXPANSION", "Simplify the PDF or upload TXT.")
                        text = pdf_page_text(page)[1]
                        remaining -= len(text) + bool(pages)
                        if remaining < 0:
                            raise Failure(413, "TEXT_TOO_LONG", "Shorten the extracted text.")
                        pages.append(text)
                    result = "\n".join(pages)
                    if not result.strip():
                        raise DocumentError("No text")
                    return checked_text(result, limit)
            elif data.startswith((b"%PDF-", b"PK\x03\x04")):
                raise ValueError
            return checked_text(extract_text(path), limit)
        except Failure:
            raise
        except UnicodeDecodeError:
            raise Failure(422, "INVALID_ENCODING", "Save text as UTF-8.") from None
        except DocumentError:
            if suffix == ".pdf":
                raise Failure(422, "NO_PDF_TEXT", "Upload a text PDF or TXT. OCR is unavailable.") from None
            raise Failure(422, "EMPTY_DOCUMENT", "No readable text found.") from None
        except Exception:
            raise Failure(422, "INVALID_DOCUMENT", "Check the document format and integrity.") from None
