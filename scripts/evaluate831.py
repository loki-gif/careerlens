"""Offline two-page PDF and ranked evidence replay."""
import json
import os
import sys
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject as N
from src.extract_text import pdf_page_text
from src.scoring import score_analysis
from . import evaluate83 as e, fixtures831 as f

ROOT = Path("outputs/phase831")


def save(name, data):
    path = ROOT / (name + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf8")


def history():
    return {p.as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in [Path(f.__file__).relative_to(Path.cwd()), *Path("outputs").rglob("*")]
            if p.is_file() and ROOT not in p.parents}


def document(path):
    writer = PdfWriter()
    font = DictionaryObject({N("/Type"): N("/Font"), N("/Subtype"): N("/Type1"),
                             N("/BaseFont"): N("/Helvetica"), N("/Encoding"): N("/WinAnsiEncoding")})
    for page_text in f.PAGES:
        page = writer.add_blank_page(width=612, height=792)
        page[N("/Resources")] = DictionaryObject({N("/Font"): DictionaryObject({N("/F"): font})})
        ops = ["BT /F 9 Tf 36 750 Td 12 TL"]
        for line in page_text.splitlines():
            parts = ["<" + part.encode("cp1252").hex() + ">" for part in line.split("|")]
            ops.append("[" + " -90 ".join(parts) + "] TJ T*")
        stream = DecodedStreamObject()
        stream.set_data(("\n".join(ops) + "\nET").encode())
        page[N("/Contents")] = writer._add_object(stream)
    writer.write(str(path))


def parse(stage):
    path = ROOT / "documents" / (stage + ".pdf")
    path.parent.mkdir(parents=True, exist_ok=True)
    document(path)
    pages = list(PdfReader(path).pages)
    raw, spaced = zip(*(pdf_page_text(p) for p in pages))
    cleaned = e.clean_text("\n".join(spaced))
    records = e.extract_structured_evidence(cleaned, include_short=True)
    save("parsing/" + stage, dict(raw=raw, spaced=spaced, cleaned=cleaned, records=records,
                                  layout=[p.extract_text(extraction_mode="layout") for p in pages]))
    statements = [r["evidence"] for r in records]
    return cleaned, dict(tokens=sum(t in cleaned for t in f.TOKENS),
                         spaces=sum(t in cleaned for t in f.SPACE), wraps=sum(t in cleaned for t in f.WRAPS),
                         skills=sum(t in statements for t in f.SKILLS), prose=sum(t in statements for t in f.PROSE),
                         titles=sum(any(r["evidence"].startswith(k) and r["source_title"] == v for r in records)
                                    for k, v in f.TITLES.items()), records=len(records),
                         duplicates=len(records)-len({tuple(r.values()) for r in records}))


def assess(case, template):
    term, text, section, quality, level, status, gap, relevant = case
    pool = [("Implemented Flask routes.", "projects"), ("Tested network cables.", "experience"),
            ("Data operations", "skills"), ("Prepared reports.", "experience")]
    if term == "Python" and not level:
        pool += [("Python", "skills"), ("Python fundamentals", "training"),
                 ("Experience with Python.", "summary"), ("Python programming", "skills")]
    pool.append((text, section))
    records = [e.ResumeEvidence(t, s, None, None) for t, s in pool]
    req = e.JobRequirement("R1", term, e.Priority.REQUIRED, proficiency=level, method="local_rule",
                           category="OTHER" if term == "work eligibility" else "TECHNICAL_SKILL")
    rows = e.hybrid_match([req], records, e.CONFIG)
    result = replace(template, results=rows, evidence=records)
    result.alignment = score_analysis(result)
    m = rows[0].members[0]
    refs = [c.evidence_id for c in m.candidates]
    checks = dict(quality=m.evidence_quality == quality,
                  gap=any(gap in g.explanation.lower() for g in result.alignment.gaps)
                  if gap else not result.alignment.gaps,
                  refs=all(ref in {f"E{i+1}" for i in range(len(pool))} for ref in refs))
    if relevant:
        checks["recall"] = f"E{len(pool)}" in refs
    if level:
        checks["qualification"] = m.constraints[0].status == status
    if quality == "INSUFFICIENT":
        checks["false_positive"] = result.alignment.lower > 0
    return dict(case=case, checks=checks, member=asdict(m), pool=pool, score=asdict(result.alignment))


def run(stage):
    assert stage in ("baseline", "current") and os.environ["HF_HUB_OFFLINE"] == "1"
    import torch
    torch.set_num_threads(3)
    manifest = ROOT / "baseline/history.json"
    if stage == "baseline" and not manifest.exists():
        save("baseline/history", history())
    assert history() == json.loads(manifest.read_text(encoding="utf8"))
    cleaned, metrics = parse(stage)
    template = e.analyze_texts(cleaned, next(e.jobs("development"))[1], config=e.CONFIG)
    save("comparisons/" + stage, template.to_dict())
    for name, cases in (("dev", f.DEV), ("holdout", f.HOLDOUT)):
        rows = [assess(case, template) for case in cases]
        save(f"retrieval/{stage}-{name}", rows)
        save(f"qualifications/{stage}-{name}", [r["member"] for r in rows if r["case"][4]])
        metrics[name] = {k: [sum(c), len(c)] for k in sorted(set().union(*(r["checks"] for r in rows)))
                         for c in [[r["checks"][k] for r in rows if k in r["checks"]]]}
    save("reports/" + stage, metrics)
    print(metrics, template.alignment.counts, len(history()))


if __name__ == "__main__":
    with patch("http.client.HTTPSConnection", side_effect=AssertionError()) as transport:
        run(sys.argv[1])
        transport.assert_not_called()
