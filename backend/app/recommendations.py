"""Consent binds the selected context data, excluding only the engine's fresh nonce."""
from dataclasses import asdict
import hmac
import json
import os
import re

from src.provider import ExtractionError, RateLimited, RejectedResponse
from src.rag_config import RagConfig
from src.rag_service import recommend
from src.rag_schemas import RecommendationReport
from src.recommendation_retrieval import UNSAFE
from src.recommendation_provider import GroqGenerator, VERSION
from src.recommendation_validation import local_plan

from .contracts import Preview, Recommendations
from .errors import Failure


def configured():
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def model_id(value):
    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*(/[A-Za-z0-9_.-]+)?", value) or (
            value.startswith(("sk-", "gsk_")) or value == os.getenv("GROQ_API_KEY")):
        raise Failure(503, "PROVIDER_CONFIGURATION", "Check the provider model configuration.")
    return value


def provider_failure(error):
    failure = classify_failure(error)
    failure.diagnostics = getattr(error, "diagnostics", [])
    return failure


def classify_failure(error):
    from src.extraction_plan import code_for
    code = code_for(error)
    reasons = {
        "PROVIDER_AUTHENTICATION_FAILED": (503, "Check Groq credentials before retrying."),
        "PROVIDER_REQUEST_REJECTED": (502, "Check the configured model and structured-output support."),
        "PROVIDER_OUTPUT_TRUNCATED": (502, "Output truncated. Try a shorter section."),
        "PROVIDER_INVALID_JSON": (502, "Invalid structured output. Review the input and retry a section."),
        "PROVIDER_SCHEMA_REJECTED": (502, "Check model schema support or try a simpler section."),
        "REQUIREMENT_GROUNDING_REJECTED": (502, "No grounded rows accepted. Check the job wording."),
        "EXTRACTION_LIMIT_EXCEEDED": (422, "Reduce the description or submit individual sections."),
        "NO_ELIGIBLE_LINES": (422, "Provide eligible job requirements without contact details."),
        "PROVIDER_UNAVAILABLE": (503, "Provider unavailable. Retry later or use curated mode."),
    }
    if code in reasons:
        status, message = reasons[code]
        return Failure(status, code, message, code=="PROVIDER_UNAVAILABLE")
    if isinstance(error, RateLimited):
        return Failure(429, "RATE_LIMIT", "Provider rate limit reached. Try later.", True)
    if isinstance(error, RejectedResponse):
        return Failure(502, "INVALID_PROVIDER_RESPONSE", "Provider output could not be validated.")
    if isinstance(error, TimeoutError) or "timeout" in str(error).lower():
        return Failure(504, "PROVIDER_TIMEOUT", "Provider did not respond in time.", True)
    if "authentication" in str(error).lower() or "key missing" in str(error).lower():
        return Failure(503, "PROVIDER_CONFIGURATION", "Check provider configuration.")
    return Failure(502, "PROVIDER_FAILURE", "External processing failed.", True)


def content(ctx):
    return {k: v for k, v in ctx.items() if k != "context_id"}


class Collector:
    local = True
    name = model = "preview"

    def __init__(self):
        self.contexts = []

    def generate(self, ctx):
        self.contexts.append(content(ctx))
        return local_plan(ctx)


def unsafe(entry):
    # The parser may have separated an instruction from a neighboring claim.
    return (any(UNSAFE.search(e.evidence) for e in entry.result.evidence)
            or any(UNSAFE.search(term) for g in entry.result.results
                   for term in (g.requirement.text, *g.requirement.skills)))


def blocked(entry, mode):
    result = RecommendationReport(mode, "disabled", entry.result.metadata.extraction.method,
                                  list(entry.result.metadata.warnings))
    result.abstentions.append(dict(requirement_id=None, category="ABSTAIN", code="UNSAFE_INPUT_CONTEXT",
                                   reason="External context withheld. Check for sensitive data or instructions."))
    return result


def preview(state, entry):
    collector = Collector()
    report = (blocked(entry, "rag") if unsafe(entry) else
              recommend(entry.result, RagConfig("rag"), generator=collector, model=state.model))
    model = model_id(os.getenv("GROQ_RAG_MODEL", "openai/gpt-oss-20b"))
    payload = [entry.consent_nonce, entry.view.analysis_id, entry.view.review.revision, VERSION, "groq", model, collector.contexts]
    token = hmac.digest(state.secret, json.dumps(payload, sort_keys=True).encode(), "sha256").hex()
    view = Preview(analysis_id=entry.view.analysis_id, revision=entry.view.review.revision, provider="groq", model=model,
                   contexts=collector.contexts, preview_token=token,
                   warnings=report.warnings + [item["reason"] for item in report.abstentions] +
                   ["Statements can contain personal details. Review every context before authorizing."],
                   excluded="Raw files, unrelated statements and project titles are excluded. "
                            "A fresh context ID, system prompt and response schema accompany each request.")
    return view, collector.contexts


class ApprovedGenerator(GroqGenerator):
    failure = None

    def __init__(self, options, contexts, expected_model):
        super().__init__(options)
        self.client.usage = {}
        self.remaining = iter(contexts)
        if self.model != expected_model:
            raise stale()

    def generate(self, context):
        if content(context) != next(self.remaining, None):
            self.failure = stale()
            raise self.failure
        try:
            return super().generate(context)
        except (ExtractionError, TimeoutError) as exc:
            self.failure = provider_failure(exc)
            raise


def stale():
    return Failure(409, "STALE_PREVIEW", "Preview this analysis again before approving.")


def generate(state, entry, body):
    external = body.mode != "rule-based" and body.allow_external_resume_context
    if body.mode == "rag" and not external:
        raise Failure(403, "CONSENT_REQUIRED", "Authorize selected resume context for this request.")
    options = RagConfig(body.mode, external)
    generator = None
    if external:
        view, contexts = preview(state, entry)
        if not hmac.compare_digest((body.preview_token or "").encode(), view.preview_token.encode()):
            raise stale()
        if unsafe(entry):
            response = Recommendations(analysis_id=entry.view.analysis_id, revision=entry.view.review.revision, **asdict(blocked(entry, body.mode)))
            state.store.update(entry, response)
            return response
        if configured():
            generator = ApprovedGenerator(options, contexts, view.model)

            def still_current():
                if state.store.get(entry.view.analysis_id) is not entry:
                    generator.failure = stale()
                    raise generator.failure

            generator.client.before_send = still_current
        elif body.mode == "rag":
            raise Failure(503, "PROVIDER_CONFIGURATION", "External recommendations unavailable.")
        else:
            # Explicitly withhold consent on a local fallback to avoid a configuration race.
            options = RagConfig("auto")
    if state.store.get(entry.view.analysis_id) is not entry:
        raise stale()
    report = recommend(entry.result, options, model=state.model, generator=generator)
    if external and not generator and report.fallback:
        report.fallback_reason = "No generation provider configured"
    if generator and generator.failure and (body.mode == "rag" or generator.failure.status == 409):
        raise generator.failure
    if body.mode == "rag" and any(d["status"] == "FAILED" for d in report.decisions):
        raise provider_failure(RuntimeError())
    response = Recommendations(analysis_id=entry.view.analysis_id, revision=entry.view.review.revision, **asdict(report))
    state.store.update(entry, response)
    return response
