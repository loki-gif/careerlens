"""Local interval arithmetic on Phase 4 assessments. No document or cosine inputs."""
from collections import Counter
from math import fsum

from .exact_matching import EQUIVALENTS
from .gap_analysis import gaps_for
from .schemas import (AlignmentScore, AnalysisResult, MemberScore, Priority,
                      RequirementScore, ScoringPolicy)


def _canonical(term):
    term = " ".join(term.casefold().split())
    return next((pair[0] for pair in EQUIVALENTS if term in pair), term)


def _member(member, policy):
    claims = [c.assessment for c in member.candidates]
    qualities = {a.quality for a in claims}
    conflict = any(a.reason == "MIXED" for a in claims) or (
        "NEGATED" in qualities and bool(qualities - {"NEGATED", "INSUFFICIENT"}))
    ids = sorted({c.evidence_id for c in member.candidates} |
                 {q.evidence_id for q in member.constraints if q.evidence_id})
    statuses = {q.status for q in member.constraints}
    if not statuses:
        status = "NOT_APPLICABLE"
    elif "BELOW" in statuses:
        status = "BELOW"
    elif statuses <= {"MET", "COMPLETED"}:
        status = "MET"
    else:
        status = "UNVERIFIED"

    quality = member.evidence_quality
    if quality != "INSUFFICIENT" and quality not in qualities:
        raise ValueError("Missing evidence assessment for claimed quality.")
    credit = policy.credit(quality)
    reasons = [quality, status] + sorted({a.reason for a in claims})
    if conflict:
        reasons.append("CONTRADICTORY_EVIDENCE")
    if status == "BELOW":
        low = high = 0.
    elif conflict or status == "UNVERIFIED" or member.outcome == "NOT_ASSESSABLE":
        low, high = 0., 1.
        if not conflict and status != "UNVERIFIED":
            reasons.append("MANUAL_REVIEW")
    elif member.outcome == "NO_EVIDENCE_RETRIEVED":
        low = high = 0.
    elif member.outcome in ("SUPPORTED", "MENTION_ONLY"):
        if credit == 1 and member.outcome != "SUPPORTED":
            raise ValueError("Inconsistent support assessment.")
        low = high = credit
    else:
        raise ValueError("Missing or unknown member assessment.")
    support = sorted({c.evidence_id for c in member.candidates
                      if c.assessment.quality == quality and quality not in ("INSUFFICIENT", "NEGATED")})
    details = sorted({c.assessment.explanation for c in member.candidates
                      if c.assessment.quality == quality})
    return MemberScore(member.text, member.outcome, quality, credit, ids, support, member.constraints,
                       status, low, high, reasons, " ".join([member.explanation, *details]))


def _group(row, policy):
    req = row.requirement
    if not row.outcome:
        raise ValueError("Expected completed hybrid assessments.")
    if not row.members and req.relationship == "SINGLE":
        raise ValueError("Missing hybrid member assessment.")
    for m in row.members:
        kinds = {q.kind for q in m.constraints}
        if ((req.duration and "duration" not in kinds)
                or (req.proficiency and "proficiency" not in kinds)
                or (req.category in ("EDUCATION", "CERTIFICATION") and req.category.lower() not in kinds)):
            raise ValueError("Missing qualification assessment.")
    members = sorted((_member(m, policy) for m in row.members), key=lambda m: m.text)
    names = {_canonical(m.text) for m in members}
    expected = {_canonical(t) for t in req.skills or (req.text,)}
    relation = req.relationship
    valid = names == expected and len(names) == len(members) and (
        (relation == "SINGLE" and len(names) == 1) or
        (relation in ("ANY_OF", "ALL_OF") and len(names) >= 2))
    limitation = req.limitation
    if not valid:
        lower, upper = 0., 1.
        limitation = "Ambiguous or incomplete logical members."
        members = []
    elif relation == "ANY_OF":
        lower = max(m.lower for m in members)
        upper = max(m.upper for m in members)
    else:
        lower = fsum(m.lower for m in members) / len(members)
        upper = fsum(m.upper for m in members) / len(members)
    if lower != upper:
        outcome = "UNRESOLVED"
    elif lower == 1:
        outcome = "SUPPORTED"
    elif any(m.lower == 1 for m in members):
        outcome = "PARTIALLY_SUPPORTED"
    elif any(m.constraint_status == "BELOW" for m in members):
        outcome = "BELOW"
    elif any(m.quality not in ("INSUFFICIENT", "NEGATED") for m in members):
        outcome = "MENTION_ONLY"
    else:
        outcome = "NO_EVIDENCE"
    priority = Priority(req.priority)
    weight = getattr(policy, priority.value.lower())
    return RequirementScore([req.id], req.text, priority, relation, members, outcome,
                            weight, lower, upper, weight * lower, weight * upper,
                            lower if lower == upper else None, limitation)


def _groups(rows, policy, warnings):
    unique = {}
    for row in sorted(rows, key=lambda r: r.requirement.id):
        req = row.requirement
        terms = tuple(sorted(_canonical(t) for t in req.skills or (req.text,)))
        key = (terms, req.priority, req.category, req.relationship, req.duration, req.proficiency)
        group = _group(row, policy)
        if key in unique:
            first = unique[key]
            if req.id not in first.requirement_ids:
                first.requirement_ids.append(req.id)
            if (first.lower, first.upper) != (group.lower, group.upper):
                warnings.append(f"{req.id}: conflicting duplicate assessments require review.")
                first.lower, first.upper = 0., 1.
                first.weighted_lower, first.weighted_upper = 0., first.weight
                first.score, first.outcome, first.members = None, "UNRESOLVED", []
                first.limitation = "Conflicting assessments of equivalent requirements."
            continue
        for other, prior in unique.items():
            if any(a == b or a.startswith(b + " ") or b.startswith(a + " ")
                   for a in terms for b in other[0]):
                warnings.append(f"Review overlap between {prior.requirement_ids[0]} and {req.id}.")
        unique[key] = group
    return list(unique.values())


def score_analysis(result: AnalysisResult, policy: ScoringPolicy | None = None) -> AlignmentScore:
    if result.metadata.matching_mode != "hybrid":
        raise ValueError("Scoring requires hybrid matching.")
    if policy is None:
        policy = result.metadata.config.scoring_policy
    if not isinstance(policy, ScoringPolicy):
        raise ValueError("Expected a ScoringPolicy.")
    warnings = ["Heuristic evidence alignment only. Review the original claims and extraction scope."]
    if result.metadata.extraction and result.metadata.extraction.method == "curated":
        warnings.append("Curated extraction covers 15 skills. Omitted requirements and qualifications "
                        "are outside all scores and bounds.")
    groups = _groups(result.results, policy, warnings)
    resolved = [g for g in groups if g.score is not None]
    total = fsum(g.weight for g in groups)
    known = fsum(g.weight for g in resolved)
    unknown = fsum(g.weight for g in groups if g.score is None)
    if unknown:
        warnings.append("Conditional alignment excludes unresolved groups. Read coverage and bounds together.")
    if not total:
        warnings.append("No requirements available for scoring.")
    coverage = {}
    for p in Priority:
        weight = fsum(g.weight for g in groups if g.priority == p)
        coverage[p.value] = fsum(g.weight for g in resolved if g.priority == p) / weight if weight else None
    counts = Counter(g.outcome for g in groups)
    for key in ("SUPPORTED", "PARTIALLY_SUPPORTED", "MENTION_ONLY", "BELOW", "NO_EVIDENCE", "UNRESOLVED"):
        counts.setdefault(key, 0)
    gaps = [gap for g in groups for gap in gaps_for(g, total)]
    gaps.sort(key=lambda gap: (gap.category == "ALTERNATIVE_SATISFIED",
                              gap.priority != Priority.REQUIRED, -gap.group_headroom, gap.requirement_id))
    return AlignmentScore(
        "evidence-alignment/v1", policy,
        fsum(g.weighted_lower for g in resolved) / known if known else None,
        fsum(g.weighted_lower for g in groups) / total if total else None,
        fsum(g.weighted_upper for g in groups) / total if total else None,
        known / total if total else None, coverage, len(groups), dict(counts),
        total, known, unknown, groups, gaps, warnings)
