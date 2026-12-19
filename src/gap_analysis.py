"""Rule-based review prompts. Headroom is shared by every gap in a group."""
from .schemas import GapRecord

GUIDANCE = {
    "PARTIAL_REQUIREMENT": ("Only part of the mandatory group has practical support.",
                            "Review each remaining member independently."),
    "MENTION_WITHOUT_DEMONSTRATION": ("A mention leaves practical use unclear.",
                                      "Describe a concrete application if you have one."),
    "LIMITED_EXPOSURE": ("The claim describes learning or familiarity.",
                         "Distinguish coursework from any applied work."),
    "QUALIFICATION_UNVERIFIED": ("An explicit qualification remains unverified.",
                                 "Clarify dates, level or credential status if documented."),
    "QUALIFICATION_BELOW_REQUIREMENT": ("A stated qualification falls below the minimum.",
                                        "Check the stated minimum and the scope of the claim."),
    "CONTRADICTORY_EVIDENCE": ("The retrieved claims appear inconsistent.",
                               "Review the referenced claims together and clarify their scope."),
    "MANUAL_REVIEW": ("Automated assessment is inconclusive.", "Review the source statements manually."),
    "ALTERNATIVE_SATISFIED": ("One alternative has sufficient support.",
                              "No evidence for the other options is required."),
}


def _labels(member, priority):
    if "CONTRADICTORY_EVIDENCE" in member.reasons:
        yield "CONTRADICTORY_EVIDENCE"
    if member.constraint_status == "BELOW":
        yield "QUALIFICATION_BELOW_REQUIREMENT"
    if any(q.status not in ("BELOW", "MET", "COMPLETED") for q in member.constraints):
        yield "QUALIFICATION_UNVERIFIED"
    if member.lower != member.upper or member.constraint_status == "BELOW":
        if "MANUAL_REVIEW" in member.reasons:
            yield "MANUAL_REVIEW"
    elif member.quality == "LEARNING_OR_FAMILIARITY":
        yield "LIMITED_EXPOSURE"
    elif member.quality in ("CONTEXTUAL", "MENTION_ONLY"):
        yield "MENTION_WITHOUT_DEMONSTRATION"
    elif member.lower == 0:
        yield priority.value + "_EVIDENCE_GAP"


def gaps_for(group, total):
    def record(category, member=None):
        explanation, action = GUIDANCE.get(category, (
            "No supporting evidence retrieved from the supplied resume.",
            "Review relevant work and add evidence only if accurate."))
        if member and category == "QUALIFICATION_UNVERIFIED":
            if member.quality not in ("INSUFFICIENT", "NEGATED"):
                explanation = "Skill evidence retrieved. " + explanation
            elif {"RELATED_CONTEXT", "COMPATIBILITY"}.intersection(member.reasons):
                explanation = "Related context only. " + explanation
            else:
                explanation = "No affirmative evidence retrieved. " + explanation
        elif member and category.endswith("_EVIDENCE_GAP") and (
                {"RELATED_CONTEXT", "COMPATIBILITY"}.intersection(member.reasons)):
            explanation = "Related technology alone does not demonstrate the requested activity or native use."
        elif member and category == "MANUAL_REVIEW" and "eligibility" in member.explanation:
            explanation = "Administrative eligibility requires manual confirmation."
        scope = [member] if member else group.members
        return GapRecord(group.requirement_ids[0], group.text, group.priority, group.relationship,
                         member.text if member else None, category, explanation,
                         sorted({ref for m in scope for ref in m.evidence_ids}),
                         [q for m in scope for q in m.constraints], action,
                         (group.weight - group.weighted_lower) / total)

    if not group.members:
        yield record("MANUAL_REVIEW")
    elif group.relationship == "ANY_OF":
        best = max(group.members, key=lambda m: m.lower)
        if group.lower == 1:
            yield record("ALTERNATIVE_SATISFIED", best)
        elif group.score is None:
            for member in group.members:
                if member.lower != member.upper:
                    for label in _labels(member, group.priority):
                        yield record(label, member)
        elif all(m.quality in ("NEGATED", "INSUFFICIENT") and not m.constraints for m in group.members):
            yield record(group.priority.value + "_EVIDENCE_GAP")
        else:
            for label in _labels(best, group.priority):
                yield record(label)
    else:
        if group.relationship == "ALL_OF" and group.lower < 1 and any(m.lower == 1 for m in group.members):
            yield record("PARTIAL_REQUIREMENT")
        for member in group.members:
            for label in _labels(member, group.priority):
                yield record(label, member)
