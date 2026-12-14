"""Micro-averaged synthetic extraction benchmark, independent of resume matching."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from time import perf_counter

from .dynamic_requirement_extraction import normalize
from .extraction import extract_job
from .provider import ExtractionError, Groq, RejectedResponse

DATA = Path(__file__).resolve().parents[1] / "tests/jobs.json"
PRIORITY = dict(R="REQUIRED", P="PREFERRED", U="UNSPECIFIED")
CATEGORY = dict(T="TECHNICAL_SKILL", P="TOOL_OR_PLATFORM", E="EXPERIENCE",
                B="EDUCATION", R="RESPONSIBILITY", D="DOMAIN_KNOWLEDGE",
                C="CERTIFICATION", S="SOFT_SKILL")


def gold_key(label):
    sep = "|" if "|" in label else "&"
    terms = tuple(sorted(normalize(t) for t in label.split(sep)))
    relation = "SINGLE" if len(terms) == 1 else "ANY_OF" if sep == "|" else "ALL_OF"
    return relation, terms


def attempt(job, mode):
    provider = Groq() if mode == "dynamic" else None
    start = perf_counter()
    detail = {}
    items = []
    try:
        result, meta = extract_job(job, mode, provider)
        detail["warnings"] = meta.warnings
        if meta.fallback or meta.method != mode:
            detail["status"] = "fallback"
        else:
            items = result
            partial = any(w.startswith("Rejected provider row") for w in meta.warnings)
            detail["status"] = "partial" if partial else "accepted"
    except RejectedResponse as exc:
        detail.update(status="rejected", error=str(exc), warnings=exc.warnings)
    except ExtractionError as exc:
        detail.update(status="failed", error=str(exc))
    detail["ms"] = round((perf_counter() - start) * 1000, 4)
    if provider:
        detail["usage"] = getattr(provider, "usage", {})
    return items, detail


def evaluate(mode):
    if mode not in ("curated", "dynamic"):
        raise ValueError("Benchmark requires an explicit extraction method.")
    if mode == "dynamic" and not os.getenv("GROQ_API_KEY", "").strip():
        return {"mode": mode, "status": "not executed (missing key)"}
    counts = Counter(jobs=0, expected=0, predicted=0, matched=0, failures=0,
                     duplicates=0, unsupported=0, grounded=0, alternatives=0, correct_any=0)
    details = []
    statuses = Counter()
    counts["valid_sources"] = 0
    for role, job, *labels in json.loads(DATA.read_text(encoding="utf-8")):
        gold = {gold_key(label): (PRIORITY[p], CATEGORY[c], lines)
                for label, p, c, *lines in labels}
        counts["jobs"] += 1
        counts["expected"] += len(gold)
        counts["alternatives"] += sum(k[0] == "ANY_OF" for k in gold)
        items, detail = attempt(job, mode)
        details.append(detail)
        detail.update(role=role, predictions=[], issues=[])
        statuses[detail["status"]] += 1
        counts["failures"] += detail["status"] in ("failed", "rejected", "fallback")
        issues = detail["issues"]
        seen = set()
        for item in items:
            counts["predicted"] += 1
            key = item.relationship, tuple(sorted(map(normalize, item.skills)))
            detail["predictions"].append(dict(text=item.text, relation=item.relationship,
                                              priority=item.priority, category=item.category,
                                              duration=item.duration, proficiency=item.proficiency))
            refs = {job.count("\n", 0, s.start)+1 for s in item.sources
                    if 0 <= s.start < s.end <= len(job) and job[s.start:s.end] == s.text}
            valid = bool(refs) and all(0 <= s.start < s.end <= len(job)
                                       and job[s.start:s.end] == s.text for s in item.sources)
            counts["valid_sources"] += valid
            if not valid:
                issues.append(f"Invalid source: {item.text}")
            supported = {t for (_, terms), (_, _, lines) in gold.items()
                         if refs.intersection(lines) for t in terms}
            if not set(key[1]).issubset(supported):
                counts["unsupported"] += 1
                issues.append(f"Unsupported by annotation: {item.text}")
            if key in seen:
                issues.append(f"Duplicate: {item.text}")
                counts["duplicates"] += 1
                continue
            seen.add(key)
            if key in gold:
                p, c, lines = gold[key]
                if item.priority != p:
                    issues.append(f"Priority: {item.text} expected {p}")
                if item.category != c:
                    issues.append(f"Category: {item.text} expected {c}")
                if not refs.intersection(lines):
                    issues.append(f"Wrong supporting line: {item.text}")
                counts["matched"] += 1
                counts["priority"] += item.priority == p
                counts["category"] += item.category == c
                counts["grounded"] += bool(refs.intersection(lines))
                counts["correct_any"] += key[0] == "ANY_OF"
            else:
                issues.append(f"Unmatched: {item.text}")
        detail["missing"] = [label[0] for label in labels if gold_key(label[0]) not in seen]

    total_ms = sum(d["ms"] for d in details)

    def ratio(a, b):
        return round(a / b, 5) if b else None

    tp, predicted, expected = counts["matched"], counts["predicted"], counts["expected"]
    return dict(mode=mode, counts=counts, precision=ratio(tp, predicted),
                recall=ratio(tp, expected), f1=ratio(2*tp, predicted+expected),
                priority_accuracy=ratio(counts["priority"], tp),
                category_accuracy=ratio(counts["category"], tp),
                duplicate_rate=ratio(counts["duplicates"], predicted),
                unsupported_rate=ratio(counts["unsupported"], predicted),
                grounding_accuracy=ratio(counts["grounded"], tp),
                alternative_accuracy=ratio(counts["correct_any"], counts["alternatives"]),
                valid_source_rate=ratio(counts["valid_sources"], predicted),
                total_ms=round(total_ms, 3), mean_ms=round(total_ms / len(details), 4),
                statuses=statuses, jobs=details)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["curated", "dynamic"], default="curated")
    print(json.dumps(evaluate(parser.parse_args().mode), indent=2))
