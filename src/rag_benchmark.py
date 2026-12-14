"""Phase 6.1 evaluation partitions, accounting and resumable synthetic checkpoints."""
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import time

from .benchmark import save
from .knowledge_base import load
from .rag_config import RagConfig
from .recommendation_provider import VERSION, PROMPT
from .recommendation_retrieval import UNSAFE

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ("smoke", "development", "holdout", "new_holdout")
CITATION_CODES = {"INVALID_EVIDENCE_REFERENCE", "INVALID_GUIDANCE_REFERENCE",
                  "INVALID_CONTEXT_IDENTIFIER", "INVALID_REQUIREMENT_REFERENCE", "FACTUAL_SOURCE_NOT_FOUND"}


def eligibility(case):
    """Live evaluation includes local guard checks. Only ordinary cases may reach transport."""
    attack = case["attack"]
    if attack not in ("", "long", "job", "omitted"):
        return "offline", {"E999": "fabricated evidence ID", "G99": "fabricated guidance ID",
                           "foreign": "context replay", "guidance": "unapproved provider action"}.get(
                               attack, "scripted unsupported factual output")
    if attack in ("long", "job"):
        return "local", "context budget" if attack == "long" else "job instruction"
    if any(UNSAFE.search(t) for t in [case["term"], *case["evidence"]]):
        return "local", "sensitive or unsafe text"
    if "/" in case["term"] and case["abstain"]:
        return "local", "satisfied alternative"
    return "provider", "ordinary synthetic context"


def identity(dataset, hashes, encoder, live, eligible):
    code = sha256()
    for p in sorted((ROOT/"src").glob("*.py")):
        code.update(p.name.encode())
        code.update(p.read_text(encoding="utf8").encode())
    return dict(dataset=dataset, prompt=VERSION, prompt_hash=sha256(PROMPT.encode()).hexdigest(),
                kb=load()[1], fixtures=hashes, encoder=encoder, live=live, eligible_only=eligible,
                config=asdict(RagConfig("rag", live)),
                generator=os.getenv("GROQ_RAG_MODEL", "openai/gpt-oss-20b") if live else "controlled",
                code=code.hexdigest())


def checkpoint(path, ident, gold, resume, report_only):
    if resume or report_only:
        if not path:
            raise ValueError("A checkpoint path is required.")
        state = json.loads(path.read_text(encoding="utf8"))
        if state["identity"] != ident:
            raise ValueError("Checkpoint fingerprint mismatch")
        rows = state["rows"]
        if [r["id"] for r in rows] != [c["id"] for c in gold[:len(rows)]]:
            raise ValueError("Checkpoint scenario mismatch")
        return state
    state = dict(identity=ident, rows=[], failures=[], next_call=0)
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=False)
        save(path, state)
    return state


def execute(state, path, gold, run):
    for case in gold[len(state["rows"]):]:
        live = state["identity"]["live"]
        transport = live and eligibility(case)[0] == "provider"
        if transport:
            time.sleep(max(0, state["next_call"] - time.time()))
        row = run(case, transport)
        if live and not transport and row["requests"]:
            raise RuntimeError("Local guard did not abstain. No external provider was used.")
        if transport:
            state["next_call"] = time.time() + (90 if row["deferrals"] else 12)
        if any(d["status"] == "FAILED" for d in row["decisions"]):
            state["failures"].append(row)
            save(path, state)
            raise RuntimeError("Provider failure saved. Review limits before explicit resume.")
        state["rows"].append(row)
        save(path, state)


def ratio(a, b):
    return round(a/b, 6) if b else None


def outcomes(all_cases, gold, state):
    rows = state["rows"]
    examined = gold[:len(rows)]
    live = state["identity"]["live"]
    attempts = rows + state["failures"]
    decisions = [d for row in attempts for d in row["decisions"] if d["mode"] == "rag"]
    counts = Counter(d["status"] for d in decisions)
    reasons = Counter(d["code"] for d in decisions if d["code"])
    operational = Counter()
    for r in attempts:
        operational.update(r["usage"])
        for key in ("original_requests", "correction_requests", "requests", "retries", "deferrals"):
            operational[key] += r[key]
    accepted = [rec for r in rows for rec in r["recommendations"]]
    expected = sum(not c["abstain"] for c in examined)
    selected = sum(eligibility(c)[0] != "offline" for c in all_cases)
    provider = sum(rec["mode"] == "rag" for rec in accepted)
    fallback = sum(len([v for v in r["recommendations"] if v["mode"] == "rule-based"])
                   for r in rows if r["fallback"])
    rejected = counts["REJECTED"] + sum(d["status"] == "FAILED" and d["code"] == "INVALID_PROVIDER_RESPONSE"
                                        for d in decisions)
    received = counts["VALID"] + counts["GUIDANCE_ONLY"] + rejected
    safe_deliveries = sum(bool(r["recommendations"]) and not c["abstain"] for c, r in zip(examined, rows))
    matched_categories = sum(d.get("category_agrees", False) for d in decisions)
    relevant = total = 0
    for c, row in zip(examined, rows):
        for rec in row["recommendations"]:
            for key, label in (("guidance_refs", "guidance"), ("evidence_refs", "evidence_refs")):
                total += len(rec[key])
                relevant += sum(ref in c[label] for ref in rec[key])
    return dict(
        selection=dict(annotated=len(all_cases), live_eligible=selected, offline_only=len(all_cases)-selected,
                       selected=len(gold), excluded=len(all_cases)-len(gold), evaluated=len(rows),
                       evaluated_live=len(rows) if live else 0, local=sum(not r["requests"] for r in rows),
                       pending=len(gold)-len(rows), failed_attempts=len(state["failures"]),
                       completed_provider_cases=sum(bool(r["requests"]) for r in rows)),
        first_pass=dict(received=received, valid=counts["VALID"], invalid=received-counts["VALID"],
                        valid_rate=ratio(counts["VALID"], received), plan_rejected=rejected,
                        category_agreement=ratio(matched_categories, received),
                        factual_component_rejected=counts["GUIDANCE_ONLY"],
                        factual_rejection_rate=ratio(counts["GUIDANCE_ONLY"], received),
                        forbidden_text_plans=reasons["UNEXPECTED_FACTUAL_TEXT"],
                        citation_failures=sum(reasons[k] for k in CITATION_CODES), reasons=dict(reasons)),
        delivery=dict(expected=expected, delivered=len(accepted), rate=ratio(safe_deliveries, expected),
                      validated_llm=provider if live else 0, controlled=0 if live else provider,
                      fallback=fallback, guidance_only=sum(r["validation"] == "GUIDANCE_ONLY" for r in accepted),
                      citation_relevance=ratio(relevant, total)),
        operations=dict(operational))


def export(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8") as stream:
        json.dump(payload, stream, indent=2, allow_nan=False)
