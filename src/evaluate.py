"""Micro-averaged synthetic extraction benchmark, independent of resume matching."""
import argparse
from collections import Counter
import json
import os
from .benchmark import execute, reliability, save, unpack, SUCCESS, DATASETS
from .rate_limits import RetryPolicy
from time import perf_counter

from .dynamic_requirement_extraction import normalize
from .extraction import extract_job
from .provider import ExtractionError, Groq, RejectedResponse, RateLimited

PRIORITY = dict(R="REQUIRED", P="PREFERRED", U="UNSPECIFIED")
CATEGORY = dict(T="TECHNICAL_SKILL", P="TOOL_OR_PLATFORM", E="EXPERIENCE",
                B="EDUCATION", R="RESPONSIBILITY", D="DOMAIN_KNOWLEDGE",
                C="CERTIFICATION", S="SOFT_SKILL")


def gold_key(label):
    sep = "|" if "|" in label else "&"
    terms = tuple(sorted(normalize(t) for t in label.split(sep)))
    relation = "SINGLE" if len(terms) == 1 else "ANY_OF" if sep == "|" else "ALL_OF"
    return relation, terms


def attempt(job, mode, policy=RetryPolicy()):
    provider = Groq(policy) if mode == "dynamic" else None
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
            detail["retries"] = meta.retries
            detail["corrections"] = meta.semantic_requests + meta.omission_requests
            partial = meta.status == "PARTIAL_EXTRACTION"
            detail["status"] = "partial" if partial else "accepted"
    except RateLimited as exc:
        detail.update(status="deferred", error=str(exc))
    except RejectedResponse as exc:
        detail.update(status="rejected", error=str(exc), warnings=exc.warnings)
    except ExtractionError as exc:
        detail.update(status="failed", error=str(exc))
    detail["ms"] = round((perf_counter() - start) * 1000, 4)
    if provider:
        detail["events"] = provider.events
        detail["usage"] = getattr(provider, "usage", {})
    return items, detail


def evaluate(mode, *, dataset="development", request_delay=0, policy=RetryPolicy(),
             output=None, resume=False, retry_failed=False):
    if mode not in ("curated", "dynamic"):
        raise ValueError("Benchmark requires an explicit extraction method.")
    if mode == "dynamic" and not os.getenv("GROQ_API_KEY", "").strip():
        return {"mode": mode, "status": "not executed (missing key)"}
    counts = Counter(jobs=0, expected=0, predicted=0, matched=0, failures=0,
                     duplicates=0, unsupported=0, grounded=0, alternatives=0, correct_any=0)
    details = []
    statuses = Counter()
    counts["valid_sources"] = 0
    jobs, state, path = execute(mode, attempt, policy, dataset, request_delay, output, resume, retry_failed)
    conditional_expected = 0
    for (role, job, *labels), row in zip(jobs, state["rows"], strict=True):
        attributes = {gold_key(label[0]): label[-1] for label in labels if isinstance(label[-1], dict)}
        for annotation in attributes.values():
            for field in annotation:
                counts[field + "_expected"] += 1
        gold = {gold_key(label): (PRIORITY[p], CATEGORY[c], [n for n in lines if isinstance(n, int)])
                for label, p, c, *lines in labels}
        counts["jobs"] += 1
        counts["expected"] += len(gold)
        counts["alternatives"] += sum(k[0] == "ANY_OF" for k in gold)
        counts["compounds"] += sum(k[0] == "ALL_OF" for k in gold)
        detail = dict(row or {"status": "deferred", "ms": 0})
        items = [unpack(r) for r in detail.pop("records", [])]
        if detail["status"] in SUCCESS:
            conditional_expected += len(gold)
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
                counts["correct_all"] += key[0] == "ALL_OF"
                for field, expected_value in attributes.get(key, {}).items():
                    counts[field + "_correct"] += normalize(getattr(item, field) or "") == normalize(expected_value)
            else:
                issues.append(f"Unmatched: {item.text}")
        detail["missing"] = [label[0] for label in labels if gold_key(label[0]) not in seen]

    total_ms = sum(d["ms"] for d in details)

    def ratio(a, b):
        return round(a / b, 5) if b else None

    tp, predicted, expected = counts["matched"], counts["predicted"], counts["expected"]
    result = dict(mode=mode, counts=counts, precision=ratio(tp, predicted),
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
    result.update(identity=state["identity"], runs=state["runs"], resumed=resume,
                  reliability=reliability(state),
                  conditional=dict(expected=conditional_expected, precision=ratio(tp, predicted),
                                   recall=ratio(tp, conditional_expected),
                                   f1=ratio(2*tp, predicted+conditional_expected)),
                  compound_accuracy=ratio(counts["correct_all"], counts["compounds"]),
                  duration_accuracy=ratio(counts["duration_correct"], counts["duration_expected"]),
                  proficiency_accuracy=ratio(counts["proficiency_correct"], counts["proficiency_expected"]))
    state["summary"] = {k: v for k, v in result.items() if k != "jobs"}
    state["summary"]["diagnostics"] = [
        {k: d[k] for k in ("role", "status", "issues", "missing")} for d in details
    ]
    save(path, state)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["curated", "dynamic"], default="curated")
    parser.add_argument("--dataset", choices=DATASETS, default="development")
    parser.add_argument("--request-delay", type=float, default=5)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--max-delay", type=float, default=60)
    parser.add_argument("--retry-budget", type=float, default=90)
    parser.add_argument("--output")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--retry-failed", action="store_true")
    args = vars(parser.parse_args())
    try:
        policy = RetryPolicy(args.pop("max_retries"), args.pop("max_delay"), args.pop("retry_budget"))
        print(json.dumps(evaluate(policy=policy, **args), indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
