"""Validate guidance first. Only the application can render a factual statement."""
from dataclasses import dataclass


class Rejection(ValueError):
    """Fixed codes only. Never echo provider input."""


@dataclass(frozen=True)
class Decision:
    action: str
    bullet: str | None = None
    factual_rejection: str | None = None


def eligible(ctx):
    if (ctx["category"] != "HIGHLIGHT_EXISTING_EVIDENCE" or ctx["constraints"]
            or any(e["quality"] == "NEGATED" for e in ctx["evidence"])):
        return {}
    return {e["id"]: e["text"] for e in ctx["evidence"] if e["quality"] == "DEMONSTRATED"}


def local_plan(ctx):
    plan = dict(context_id=ctx["context_id"], requirement_id=ctx["requirement_id"],
                category=ctx["category"], evidence_refs=[e["id"] for e in ctx["evidence"]],
                guidance_refs=[ctx["guidance"][0]["id"]])
    if choices := eligible(ctx):
        plan["highlight_id"] = next(iter(choices))
    return plan


def guidance(plan, ctx):
    required = {"context_id", "requirement_id", "category", "guidance_refs", "evidence_refs"}
    if type(plan) is not dict or not required <= plan.keys():
        raise Rejection("INVALID_PROVIDER_RESPONSE")
    if plan.keys() - required - {"highlight_id"}:
        if plan.keys() - required - {"highlight_id"} == {"suggested_bullet"}:
            raise Rejection("UNEXPECTED_FACTUAL_TEXT")
        raise Rejection("INVALID_PROVIDER_RESPONSE")
    if plan["context_id"] != ctx["context_id"]:
        raise Rejection("INVALID_CONTEXT_IDENTIFIER")
    if plan["requirement_id"] != ctx["requirement_id"]:
        raise Rejection("INVALID_REQUIREMENT_REFERENCE")
    if plan["category"] != ctx["category"]:
        raise Rejection("PROVIDER_ABSTAIN" if plan["category"] == "ABSTAIN" else "CATEGORY_NOT_ALLOWED")
    for source in ("evidence", "guidance"):
        refs = plan[source + "_refs"]
        available = {item["id"] for item in ctx[source]}
        if (type(refs) is not list or any(type(r) is not str for r in refs)
                or len(set(refs)) != len(refs) or not set(refs) <= available):
            raise Rejection(f"INVALID_{source.upper()}_REFERENCE")
        if source == "guidance" and not 1 <= len(refs) <= 2:
            raise Rejection("INVALID_GUIDANCE_REFERENCE")
        if source == "evidence" and set(refs) != available:
            raise Rejection("INVALID_EVIDENCE_REFERENCE")
    docs = {g["id"]: g["content"] for g in ctx["guidance"]}
    return " ".join(docs[ref] for ref in plan["guidance_refs"])


def validate(plan, ctx):
    action = guidance(plan, ctx)
    ref = plan.get("highlight_id")
    if ref is None:
        return Decision(action)
    if type(ref) is not str or ref not in plan["evidence_refs"]:
        raise Rejection("FACTUAL_SOURCE_NOT_FOUND")
    if ctx["category"] == "REVIEW_CONTRADICTION":
        return Decision(action, factual_rejection="CONTRADICTORY_EVIDENCE")
    if ctx["constraints"]:
        return Decision(action, factual_rejection="QUALIFICATION_RESTRICTED")
    if ctx["category"] != "HIGHLIGHT_EXISTING_EVIDENCE":
        return Decision(action, factual_rejection="FACTUAL_BULLET_NOT_AUTHORIZED")
    if ref not in eligible(ctx):
        return Decision(action, factual_rejection="FACTUAL_SOURCE_NOT_DEMONSTRATED")
    return Decision(action, eligible(ctx)[ref])
