"""Offsets always index a single, explicitly identified document, never a best-match window."""
import re
import unicodedata

from src.dynamic_requirement_extraction import ALIASES, locate, normalize


def form_text(text):
    return re.sub(r"\r\n?|\n", "\r\n", text)


def span_ok(job, source):
    start, end = source.get("start"), source.get("end")
    return (type(start) is int and type(end) is int and 0 <= start < end <= len(job)
            and job[start:end] == source.get("text"))


def supported(row, text):
    # A lexical and structural check, not proof of entailment.
    text = unicodedata.normalize("NFC", " ".join(text.split()))
    skills = row["skills"]
    rel = row["relationship"]
    if not skills or (len(skills) == 1) != (rel == "SINGLE"):
        return False
    if any(row.get(f) and not locate(row[f], text) for f in ("duration", "proficiency")):
        return False
    scope = re.split(r"\b(?:such as|e\.g\.|for example)\s*", text, flags=re.I)[0]
    spans = []
    for term in skills:
        name = normalize(unicodedata.normalize("NFC", term))
        options = [name] + [a for a, b in ALIASES.items() if b == name]
        hit = next((m for opt in options if (m := locate(opt, scope))), None)
        if not hit or re.match(r"[- ]compatible\b", scope[hit.end():], re.I):
            return False
        spans.append(hit)
    if rel == "SINGLE":
        return not re.search(r"\bor\b", scope, re.I)
    spans.sort(key=lambda m: m.start())
    if any(a.end() > b.start() for a,b in zip(spans, spans[1:])):
        return False
    link = scope[spans[0].end():spans[-1].start()]
    choice = re.search(r"\bor\b|/", link, re.I)
    return bool(choice if rel == "ANY_OF" else not choice and re.search(r"\band\b|including|,|&",link,re.I))


def audit(job, row):
    refs = row["sources"]
    valid = bool(refs) and all(span_ok(job, s) for s in refs)
    return dict(valid_span=valid, supported=valid and any(supported(row, s["text"]) for s in refs))
