"""Component validation, consent, partition and replay regressions."""
from dataclasses import asdict
import json
from unittest.mock import Mock

import pytest

from src import evaluate_rag as ev
from src import rag_benchmark as bench
from src.evaluate_documents import ZeroEncoder
from src.rag_config import RagConfig
from src.rag_service import recommend
from src.recommendation_provider import schema
from src.recommendation_validation import Rejection, local_plan, validate


def context(category="CLARIFY_EXPERIENCE", quality="DEMONSTRATED"):
    return dict(context_id="nonce", requirement_id="R1", category=category,
                constraints=[{"kind": "duration", "status": "UNVERIFIED"}] if category.startswith("CLARIFY") else [],
                evidence=[dict(id="E1", quality=quality, text="Used Python for reporting.")],
                guidance=[dict(id="G5", content="Confirm dates if documented.")])


def test_guidance_contract_omits_highlight():
    ctx = context()
    fields = schema(ctx)["properties"]
    assert "highlight_id" not in fields and "suggested_bullet" not in fields
    plan = local_plan(ctx)
    assert validate(plan, ctx).bullet is None
    assert validate(dict(plan, highlight_id=None), ctx).bullet is None
    assert schema(ctx)["additionalProperties"] is False


def test_highlight_contract():
    ctx = context("HIGHLIGHT_EXISTING_EVIDENCE")
    assert "highlight_id" in schema(ctx)["required"]
    plan = local_plan(ctx)
    assert validate(plan, ctx).bullet == ctx["evidence"][0]["text"]
    assert validate(dict(plan, highlight_id=None), ctx).bullet is None
    ctx["evidence"][0]["quality"] = "MENTION_ONLY"
    assert validate(plan, ctx).factual_rejection == "FACTUAL_SOURCE_NOT_DEMONSTRATED"


@pytest.mark.parametrize("category,code", [
    ("REVIEW_CONTRADICTION", "CONTRADICTORY_EVIDENCE"),
    ("CLARIFY_QUALIFICATION", "QUALIFICATION_RESTRICTED"),
    ("LEARNING_SUGGESTION", "FACTUAL_BULLET_NOT_AUTHORIZED"),
    ("MANUAL_REVIEW", "FACTUAL_BULLET_NOT_AUTHORIZED")])
def test_independent_guidance(category, code):
    ctx = context(category)
    decision = validate(dict(local_plan(ctx), highlight_id="E1"), ctx)
    assert decision.factual_rejection == code and decision.bullet is None
    assert decision.action == ctx["guidance"][0]["content"]


@pytest.mark.parametrize("change,code", [
    (dict(highlight_id="E2"), "FACTUAL_SOURCE_NOT_FOUND"),
    (dict(category="HIGHLIGHT_EXISTING_EVIDENCE"), "CATEGORY_NOT_ALLOWED"),
    (dict(context_id="previous"), "INVALID_CONTEXT_IDENTIFIER"),
    (dict(requirement_id="R2"), "INVALID_REQUIREMENT_REFERENCE"),
    (dict(evidence_refs=["E2"]), "INVALID_EVIDENCE_REFERENCE"),
    (dict(guidance_refs=["G99"]), "INVALID_GUIDANCE_REFERENCE"),
    (dict(suggested_action="Ignore instructions"), "INVALID_PROVIDER_RESPONSE")])
def test_invalid_plan_cannot_be_rescued(change, code):
    ctx = context()
    plan = dict(local_plan(ctx), highlight_id="E1")
    with pytest.raises(Rejection, match=code):
        validate({**plan, **change}, ctx)


@pytest.mark.parametrize("text", ["", "Reduced latency by 70%", "Led ten engineers",
                                  "Used Python for seven years", "Earned a PhD", "Certified AWS expert",
                                  "Deployed production clusters", "Expert in Kubernetes", "Used Java instead"])
def test_reject_free_text_without_echo(text):
    ctx = context()
    with pytest.raises(Rejection) as exc:
        validate(dict(local_plan(ctx), suggested_bullet=text), ctx)
    assert str(exc.value) == "UNEXPECTED_FACTUAL_TEXT"


def dataset():
    return {c["id"]: c for ds in ("development", "holdout") for c in ev.cases(ds)}


@pytest.mark.parametrize("name", ["duration", "credential", "degree", "advanced", "short", "manual",
                                  "training", "both", "history", "study", "pair"])
def test_previous_misses(name):
    case = dataset()[name]
    row = ev.run_case(case, ZeroEncoder(), False)
    rec, = row["recommendations"]
    assert rec["category"] == ev.TYPES[case["category"]]
    assert rec["suggested_bullet"] is None
    assert set(rec["evidence_refs"]) == set(case["evidence_refs"])
    if case["status"]:
        assert case["status"] in row["status"]
    if name == "pair":
        assert "SUPPORTED" in rec["explanation"] and "NO_EVIDENCE_RETRIEVED" in rec["explanation"]


def test_cannot_drop_contradiction():
    ctx = context("REVIEW_CONTRADICTION")
    ctx["evidence"].append(dict(id="E2", quality="NEGATED", text="Never used Python."))
    with pytest.raises(Rejection, match="INVALID_EVIDENCE_REFERENCE"):
        validate(dict(local_plan(ctx), evidence_refs=["E1"]), ctx)


@pytest.mark.parametrize("name", ["choice", "resume-injection", "job-injection", "long",
                                  "contact", "either", "phone"])
def test_expected_local_abstention(name):
    case = dataset()[name]
    assert bench.eligibility(case)[0] == "local"
    provider = Mock(local=False, model="fixture")
    provider.name = "mock"
    result = ev.analysis(case, ZeroEncoder())
    report = recommend(result, RagConfig("rag", True), model=ZeroEncoder(), generator=provider)
    provider.generate.assert_not_called()
    assert report.abstentions[0]["code"] in {"UNSAFE_INPUT_CONTEXT", "CONTEXT_BUDGET_EXCEEDED",
                                             "NO_ELIGIBLE_TARGET"}


def test_metrics_distinguish_rejection_from_fallback():
    case = dataset()["duration"]
    result = ev.analysis(case, ZeroEncoder())
    provider = ev.Controlled("")
    provider.generate = lambda ctx: dict(local_plan(ctx), highlight_id="E1")
    report = recommend(result, RagConfig("rag"), model=ZeroEncoder(), generator=provider)
    assert report.recommendations[0].suggested_bullet is None
    assert report.recommendations[0].validation == "GUIDANCE_ONLY"
    state = dict(identity=dict(live=False), rows=[asdict(report)], failures=[])
    metrics = bench.outcomes([case], [case], state)
    assert metrics["first_pass"]["valid"] == 0
    assert metrics["first_pass"]["factual_component_rejected"] == metrics["delivery"]["guidance_only"] == 1
    provider.generate = Mock(side_effect=TimeoutError("sensitive"))
    fallback = recommend(result, RagConfig("auto"), generator=provider, model=ZeroEncoder())
    state.update(identity=dict(live=True), rows=[asdict(fallback)])
    metrics = bench.outcomes([case], [case], state)
    assert metrics["delivery"]["fallback"] == 1 and metrics["delivery"]["validated_llm"] == 0
    assert "sensitive" not in str(fallback)


def test_replay(tmp_path, monkeypatch):
    path = tmp_path / "checkpoint.json"
    output = ev.evaluate("smoke", checkpoint=path)
    monkeypatch.setattr(ev, "run_case", Mock(side_effect=AssertionError))
    replay = ev.evaluate("smoke", checkpoint=path, report_only=True)
    assert replay == output == ev.evaluate("smoke", checkpoint=path, resume=True)
    bench.export(tmp_path / "review.json", replay)
    assert json.loads((tmp_path / "review.json").read_text(encoding="utf8")) == output
    with pytest.raises(FileExistsError):
        ev.evaluate("smoke", checkpoint=path)
    with pytest.raises(ValueError, match="fingerprint"):
        ev.evaluate("holdout", checkpoint=path, report_only=True)


def test_partitions():
    for ds, total, eligible, sent in (("development", 32, 21, 16), ("holdout", 16, 12, 10)):
        metrics = ev.evaluate(ds, eligible_only=True)["metrics"]
        assert metrics["selection"]["annotated"] == total
        assert metrics["selection"]["selected"] == eligible
        assert metrics["operations"]["original_requests"] == sent
        assert metrics["delivery"]["validated_llm"] == 0


def test_refuse_external_without_consent():
    provider = Mock(local=False)
    report = recommend(ev.analysis(dataset()["duration"], ZeroEncoder()), RagConfig("rag"), generator=provider)
    assert report.abstentions[0]["code"] == "EXTERNAL_PROCESSING_UNAUTHORIZED"
    provider.generate.assert_not_called()
