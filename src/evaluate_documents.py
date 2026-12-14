"""Round-trip synthetic document pairs through the public file API."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from .analysis_service import analyze_documents
from .config import AnalysisConfig
from .evaluate_scoring import LABELS, cases, error
from .extract_text import extract_text


class ZeroEncoder:
    def encode(self, texts):
        return [[0., 0.] for _ in texts]


class DurationFixture:
    name = model = "synthetic-duration"

    def extract(self, lines):
        self.received = lines
        return {"requirements": [dict(line=2, skills=["Python"], category="EXPERIENCE",
                                      priority="REQUIRED", relationship="SINGLE",
                                      duration="3 years", proficiency=None)]}


def write_file(path, text):
    if path.suffix == ".txt":
        path.write_text(text, encoding="utf8")
    elif path.suffix == ".docx":
        document = Document()
        for line in text.splitlines():
            document.add_paragraph(line)
        document.save(path)
    else:
        writer = PdfWriter()
        page = writer.add_blank_page(width=612, height=792)
        font = DictionaryObject({NameObject(key): NameObject(value) for key, value in
                                 [("/Type", "/Font"), ("/Subtype", "/Type1"), ("/BaseFont", "/Helvetica")]})
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F"): font})})
        stream = DecodedStreamObject()
        commands = ["BT /F 11 Tf 36 750 Td 15 TL"]
        commands += [f"<{line.encode('ascii').hex()}> Tj T*" for line in text.splitlines()]
        stream.set_data("\n".join(commands + ["ET"]).encode("ascii"))
        page.replace_contents(stream)
        writer.write(str(path))


def evaluate_documents(real_model=False):
    if real_model:
        import torch
        torch.set_num_threads(3)
    model = None if real_model else ZeroEncoder()
    totals, failures = Counter(), []
    with TemporaryDirectory() as folder:
        for role, resume, job, terms, source, labels, status, expected in cases("documents"):
            for ext in ("txt", "pdf", "docx"):
                totals.update(dict(pairs=1, documents=2, requirements=len(terms), qualifications=int(bool(status))))
                stage = "parsing"
                try:
                    paths = [Path(folder) / f"{part}.{ext}" for part in ("resume", "job")]
                    parsed = totals["parsed"]
                    for path, content in zip(paths, [resume, job], strict=True):
                        write_file(path, content)
                        totals["parsed"] += int(extract_text(path).split() == content.split())
                    stage = "analysis"
                    config = AnalysisConfig(matching_mode="hybrid", scoring=True,
                                            extraction_mode="dynamic" if status else "curated")
                    result = analyze_documents(*paths, config=config, model=model, provider=DurationFixture())
                    score = result.alignment
                    found = {m.text.lower() for row in result.results for m in row.members}
                    totals["recovered"] += len(found & set(terms))
                    section, title, word = source
                    ids = {f"E{i}" for i, e in enumerate(result.evidence, 1)
                           if (e.section, e.source_title) == (section, title) and word in e.evidence}
                    retrieved = any(c.evidence_id in ids and c.hits for row in result.results
                                    for m in row.members if m.text.lower() == word.lower() for c in m.candidates)
                    totals["attributed"] += int(bool(ids))
                    totals["retrieved"] += int(retrieved)
                    observed = [q.status for row in result.results for m in row.members for q in m.constraints]
                    totals["qualification_agreement"] += int(bool(status) and observed == [status])
                    gold = {(s.split(":")[0], LABELS[s.split(":")[1]]) for s in labels}
                    gaps = {(g.member.lower() if g.member else "-", g.category) for g in score.gaps}
                    totals["gap_agreement"] += int(gold == gaps)
                    matched = error(score.assessable_alignment, expected) < 1e-12
                    totals["score_agreement"] += int(matched)
                    if totals["parsed"] != parsed + 2:
                        stage = "parsing"
                    elif found != set(terms):
                        stage = "requirement extraction"
                    elif not ids:
                        stage = "attribution"
                    elif not retrieved or (status and observed != [status]):
                        stage = "matching/qualification"
                    elif not matched:
                        stage = "inspect assessment and scoring"
                    elif gold != gaps:
                        stage = "gap analysis"
                    else:
                        continue
                    failures.append([role, ext, stage, sorted(found), sorted(gaps), observed, score.assessable_alignment])
                except Exception as exc:
                    failures.append([role, ext, stage, type(exc).__name__])
    return dict(encoder="MiniLM" if real_model else "zero", counts=dict(totals),
                failed_pairs=len(failures), failures=failures)
