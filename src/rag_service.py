"""Recommendations are a separate read-only pass over scored assessments."""
from copy import deepcopy
from dataclasses import asdict
import json
import os
from time import perf_counter

from .knowledge_base import retrieve
from .provider import RateLimited, RejectedResponse
from .rag_config import RagConfig
from .rag_schemas import Recommendation, RecommendationReport
from .recommendation_provider import Generator, GroqGenerator
from .recommendation_retrieval import context, select
from .recommendation_validation import local_plan, validate, Rejection


def _fallback(report, reason):
    report.fallback = True
    report.fallback_reason = reason
    report.actual_mode = "mixed" if any(r.mode == "rag" for r in report.recommendations) else "rule-based"


def _generate(generator, ctx, report):
    try:
        return generator.generate(deepcopy(ctx))
    finally:
        if isinstance(generator, GroqGenerator):
            client = generator.client
            report.original_requests += int(bool(client.events))
            report.requests += len(client.events)
            report.retries += max(0, len(client.events)-1)
            for key, value in client.usage.items():
                report.usage[key] = report.usage.get(key, 0) + value
        else:
            report.original_requests += 1
            report.requests += 1


def recommend(result, options: RagConfig | None = None, *, model=None,
              generator: Generator | None = None):
    options = options or result.metadata.config.recommendations
    if options.mode == "disabled":
        return None
    if result.metadata.matching_mode != "hybrid" or not result.alignment:
        raise ValueError("Recommendations require a scored hybrid analysis.")
    info = result.metadata.extraction
    method = info.method if info else "unknown"
    warnings = list(result.metadata.warnings)
    report = RecommendationReport(options.mode, "rule-based", method, warnings)

    def abstain(reason, rid=None, code="UNSAFE_INPUT_CONTEXT"):
        report.abstentions.append(dict(requirement_id=rid, reason=reason, category="ABSTAIN", code=code))

    if not result.results or any("Untrusted or sensitive job" in w for w in warnings):
        report.actual_mode = "disabled"
        abstain("Review job extraction before generating advice")
        return report
    scope = f"{method} extraction only. Completeness unknown."
    if info and info.status == "PARTIAL_EXTRACTION":
        scope += " Partial extraction. Review unprocessed sections."
    if info and (info.fallback or any("unprocessed" in w or "reject" in w.lower() for w in warnings)):
        scope += " Check omissions before acting."
    if method == "curated":
        scope += " Limited vocabulary."
    report.warnings.append(scope)
    if options.mode in ("rag", "auto"):
        denied = None
        if getattr(generator, "local", False) is not True and not options.allow_external_resume_context:
            denied = "External resume context not authorized"
        elif generator is None:
            if os.getenv("GROQ_API_KEY", "").strip():
                generator = GroqGenerator(options)
            else:
                denied = "No generation provider configured"
        if denied:
            if options.mode == "rag":
                report.actual_mode = "disabled"
                abstain(denied, code="EXTERNAL_PROCESSING_UNAUTHORIZED" if not options.allow_external_resume_context else "PROVIDER_UNAVAILABLE")
                return report
            _fallback(report, denied)
            generator = None
        else:
            report.actual_mode = "rag"
            report.provider, report.model = generator.name, generator.model
    else:
        generator = None

    start = perf_counter()
    targets = select(result, options)
    if not targets:
        report.retrieval_ms = (perf_counter()-start)*1000
        abstain("No eligible improvement or highlight", code="NO_ELIGIBLE_TARGET")
        return report
    try:
        ranks = retrieve([t.query for t in targets], result.metadata.config, options, model)
    except ValueError:
        report.retrieval_ms = (perf_counter()-start)*1000
        abstain("Guidance index unavailable or unapproved", code="UNAPPROVED_GUIDANCE")
        return report
    report.retrieval_ms = (perf_counter()-start)*1000
    for i, (target, ranked) in enumerate(zip(targets, ranks, strict=True), 1):
        rid = target.req.id
        try:
            ctx, omitted = context(target, ranked, scope, options)
        except ValueError as exc:
            abstain(str(exc), rid, "UNSAFE_INPUT_CONTEXT" if target.blocked and "Unsafe" in target.blocked
                    else "CONTEXT_BUDGET_EXCEEDED")
            continue
        if omitted:
            report.warnings.append(f"{rid} omitted {omitted} guidance chunks to fit budget.")
        guides = [g["id"] for g in ctx["guidance"]]
        for chunk, _ in ranked:
            if chunk.id in guides:
                report.guidance_sources[chunk.id] = {**asdict(chunk), "topics": list(chunk.topics),
                                                     "categories": list(chunk.categories)}
        report.retrieval.append(dict(requirement_id=rid, evidence=[e["id"] for e in ctx["evidence"]],
                                     guidance=guides, characters=len(json.dumps(ctx)),
                                     evidence_count=len(ctx["evidence"]), guidance_count=len(guides)))
        start = perf_counter()
        mode = "rag" if generator else "rule-based"
        decision = dict(requirement_id=rid, mode=mode, status="PENDING", code=None)
        report.decisions.append(decision)
        try:
            if generator:
                try:
                    plan = _generate(generator, ctx, report)
                except Exception as exc:
                    code = "INVALID_PROVIDER_RESPONSE" if isinstance(exc, RejectedResponse) else "PROVIDER_FAILURE"
                    decision.update(status="FAILED", code=code)
                    if isinstance(exc, RateLimited):
                        report.deferrals += 1
                    if options.mode == "rag":
                        abstain("Generation failed. Remaining requests stopped.", rid, code)
                        break
                    _fallback(report, "Provider failure. Further generation is local.")
                    generator = None
                    mode = "rule-based"
                    plan = local_plan(ctx)
            else:
                plan = local_plan(ctx)
            if mode == "rag":
                decision["category_agrees"] = isinstance(plan, dict) and plan.get("category") == target.category
            validated = validate(plan, ctx)
        except Rejection as exc:
            decision.update(status="REJECTED", code=str(exc))
            abstain(str(exc), rid, str(exc))
            continue
        finally:
            report.generation_ms += (perf_counter()-start)*1000

        if decision["status"] == "PENDING":
            decision.update(status="GUIDANCE_ONLY" if validated.factual_rejection else "VALID",
                            code=validated.factual_rejection)
        if validated.factual_rejection:
            report.warnings.append(f"{rid} factual component rejected ({validated.factual_rejection}).")
        limits = [f"{q['kind']} {q['status']}" for q in target.constraints]
        if target.topic != "highlight":
            limits.append("No factual bullet authorized.")
        report.recommendations.append(Recommendation(
            f"REC{i}", rid, target.gap_id, target.category, target.req.priority.value,
            f"{target.category.replace('_', ' ').title()} — {target.member}",
            target.reason, validated.action, validated.bullet, plan["evidence_refs"],
            plan["guidance_refs"], limits, True, "GUIDANCE_ONLY" if validated.factual_rejection else "VALIDATED", mode))
    return report
