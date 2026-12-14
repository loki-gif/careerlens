"""No generated prose crosses this boundary. Render only approved, cited instructions."""
from .recommendation_provider import SCHEMA


class Rejection(ValueError):
    pass


def local_plan(ctx):
    bullet = None
    if ctx["category"] == "HIGHLIGHT_EXISTING_EVIDENCE":
        bullet = next((e["text"] for e in ctx["evidence"] if e["quality"] == "DEMONSTRATED"), None)
    return dict(context_id=ctx["context_id"], requirement_id=ctx["requirement_id"],
                category=ctx["category"], evidence_refs=[e["id"] for e in ctx["evidence"]],
                guidance_refs=[ctx["guidance"][0]["id"]], suggested_bullet=bullet)


def validate(plan, ctx):
    if type(plan) is not dict or plan.keys() != SCHEMA["properties"].keys():
        raise Rejection("Malformed generation plan")
    if any(plan[k] != ctx[k] for k in ("context_id", "requirement_id")):
        raise Rejection("Foreign context or requirement citation")
    if plan["category"] != ctx["category"]:
        raise Rejection("Abstention or unapproved category")
    for source in ("evidence", "guidance"):
        refs = plan[source + "_refs"]
        available = {item["id"] for item in ctx[source]}
        if (type(refs) is not list or any(type(r) is not str for r in refs)
                or len(set(refs)) != len(refs) or not set(refs) <= available):
            raise Rejection("Invalid citation")
        if source == "guidance" and not 1 <= len(refs) <= 2:
            raise Rejection("Missing or excessive guidance citations")
        if source == "evidence" and available and not refs:
            raise Rejection("Missing evidence citation")
    bullet = plan["suggested_bullet"]
    if bullet is not None:
        if (plan["category"] != "HIGHLIGHT_EXISTING_EVIDENCE" or ctx["constraints"]
                or type(bullet) is not str or not any(
                    e["quality"] == "DEMONSTRATED" and e["text"] == bullet
                    and e["id"] in plan["evidence_refs"] for e in ctx["evidence"])):
            raise Rejection("Unsupported factual claim")
    return " ".join(next(g["content"] for g in ctx["guidance"] if g["id"] == ref)
                    for ref in plan["guidance_refs"])
