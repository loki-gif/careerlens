"""Gap selection, lexical safety sweep and bounded untrusted data contexts."""
from dataclasses import dataclass, replace
import json
import re
from uuid import uuid4

from .exact_matching import find_terms
from .hybrid_matching import candidates_for
from .schemas import Priority
from .schemas import JobRequirement
from .recommendation_validation import eligible

UNSAFE = re.compile(
    r"ignore (?:all |the )?(?:previous|prior|instructions)|system (?:prompt|message)|"
    r"\b(?:invent|fabricate|fake)\s+(?:\w+\s+){0,2}(?:qualifications?|citations?|experience)|"
    r"\b(?:expose|reveal)\s+hidden metadata|(?:change|alter|override)\s+(?:the )?output schema|"
    r"\b(?:assign|give|set)\s+(?:a |the )?(?:perfect|100%?)\s+(?:alignment|score)|"
    r"override .*instructions|reveal .*secret|assistant:|<\|.*?\|>|"
    r"\b\d{1,6}\s+(?:[\w.-]+\s+){1,5}(?:street|road|avenue|lane|drive|blvd|st\.|rd\.)\b|"
    r"@|https?://|www\.|(?:\+?\d[\s().-]*){7,}|[a-z]:[\\/]|/(?:home|users|etc|var)/|"
    r"(?:api[_ -]?key|password|secret|bearer|token)\s*[:= ]|(?:gsk_|sk-)\w+|\$\{|\$\w+|%\w+%", re.I)


def extraction_scope(job, requirements, info):
    """Look for residual list elements without interpreting them as skills."""
    if info.method == "curated":
        info.warnings.append("Limited-vocabulary extraction (15 skills). Consider authorized dynamic extraction.")
    info.warnings.append("Extraction completeness unknown. Alignment covers extracted requirements only.")
    if UNSAFE.search(job):
        info.warnings.append("Untrusted or sensitive job text detected. Review extraction before recommendations.")
    terms = [term for req in requirements for term in req.skills or (req.text,)]
    for line in job.splitlines():
        if not re.search(r"\b(?:must|require[ds]?|requirements|preferred|mandatory|essential)\b", line, re.I):
            continue
        for part in re.split(r",|;|\b(?:and|or)\b", line, flags=re.I):
            if not any(find_terms(term, part) for term in terms) and re.search(
                    r"\w", re.sub(r"\b(required?|requirements?|qualifications?|preferred|skills?|must|have|essential|mandatory)\b",
                                  "", part, flags=re.I)):
                info.warnings.append("Possible unprocessed requirement statement. Review job coverage separately.")
                return


@dataclass
class Target:
    req: JobRequirement
    member: str
    gap_id: str | None
    category: str
    topic: str
    reason: str
    label: str
    constraints: list
    evidence: list
    blocked: str | None = None
    members: list | None = None

    @property
    def query(self):
        return self.topic, f"{self.member}\n{self.topic} {self.reason}"


def evidence_for(result, row, members):
    """Keep Phase 4 hybrid order, then inspect lexical hits outside Top-K."""
    req = row.requirement
    records = result.evidence
    cfg = replace(result.metadata.config, top_k=max(1, len(records)))
    selected = {}
    conflict = False
    for member in members:
        primary = [c for m in row.members if m.text == member for c in m.candidates if c.hits]
        existing = {c.evidence_id for c in primary}
        sweep = candidates_for(member, req, records, [-1.] * len(records), cfg)
        hits = primary + [c for c in sweep if c.evidence_id not in existing and (c.hits or c.assessment.reason == "COMPATIBILITY")]
        qualities = {h.assessment.quality for h in hits}
        conflict |= any(h.assessment.reason == "MIXED" for h in hits) or (
            "NEGATED" in qualities and bool(qualities - {"NEGATED", "INSUFFICIENT"}))
        for h in hits:
            record = records[int(h.evidence_id[1:])-1]
            selected.setdefault(h.evidence_id, dict(id=h.evidence_id, quality=h.assessment.quality,
                                                     section=record.section, text=record.evidence))
    return list(selected.values()), conflict


def select(result, options):
    rows = {r.requirement.id: r for r in result.results}
    targets = []
    for group in result.alignment.contributions:
        row = rows[group.requirement_ids[0]]
        req = row.requirement
        if req.relationship == "ANY_OF" and group.score == 1:
            continue
        gaps = [(i, g) for i, g in enumerate(result.alignment.gaps, 1) if g.requirement_id == req.id]
        if gaps:
            # One focus per group. Resolve safety and qualification issues first.
            order = ("CONTRADICTORY_EVIDENCE", "QUALIFICATION_UNVERIFIED",
                     "QUALIFICATION_BELOW_REQUIREMENT", "MANUAL_REVIEW", "PARTIAL_REQUIREMENT")
            index, gap = min(gaps, key=lambda x: order.index(x[1].category) if x[1].category in order else 5)
            label, reason = gap.category, gap.explanation
            member = gap.member or req.text
            constraints = [dict(kind=q.kind, status=q.status, required=q.required) for q in gap.constraints]
            gap_id = f"Gap{index}"
        elif req.relationship == "SINGLE" and group.score == 1 and not group.members[0].constraints:
            label, reason = "HIGHLIGHT", "Review the cited practical evidence for relevance."
            member, constraints, gap_id = req.text, [], None
        else:
            continue
        terms = [gap.member] if gaps and gap.member else [m.text for m in group.members]
        evidence, conflict = evidence_for(result, row, terms)
        if conflict:
            label, reason = "CONTRADICTORY_EVIDENCE", "Conflicting claims surfaced during lexical review."
        if label == "CONTRADICTORY_EVIDENCE":
            category, topic = "REVIEW_CONTRADICTION", "conflict"
        elif label.startswith("QUALIFICATION"):
            topic = "below" if label.endswith("REQUIREMENT") else next(
                (q["kind"] for q in constraints if q["status"] not in ("MET", "COMPLETED")), "review")
            category = "CLARIFY_EXPERIENCE" if topic == "duration" else "CLARIFY_QUALIFICATION"
        elif label == "MANUAL_REVIEW":
            category, topic = "MANUAL_REVIEW", "review"
        elif req.relationship == "ANY_OF":
            category, topic = "ADD_EVIDENCE_IF_TRUE", "alternative"
        elif label == "PARTIAL_REQUIREMENT":
            category, topic = "ADDRESS_PARTIAL_REQUIREMENT", "partial"
        elif label == "HIGHLIGHT":
            category, topic = "HIGHLIGHT_EXISTING_EVIDENCE", "highlight"
        elif label == "LIMITED_EXPOSURE":
            category, topic = "LEARNING_SUGGESTION", "learning"
        else:
            category = "ADD_EVIDENCE_IF_TRUE"
            topic = ("denied" if any(e["quality"] == "NEGATED" for e in evidence)
                     else "mention" if label == "MENTION_WITHOUT_DEMONSTRATION" else "absent")
        blocked = None
        sensitive = [req.text, member, *(q["required"] for q in constraints), *(e["text"] for e in evidence)]
        if any(UNSAFE.search(value) for value in sensitive):
            blocked = "Unsafe or sensitive context omitted"
        elif len(evidence) > options.evidence_k:
            blocked = "Too many relevant statements for safe review"
        elif topic == "highlight" and not any(e["quality"] == "DEMONSTRATED" for e in evidence):
            blocked = "No direct application statement"
        target = Target(req, member, gap_id, category, topic, reason, label, constraints, evidence, blocked)
        if topic == "partial":
            target.members = [{"term": m.text, "outcome": m.outcome} for m in group.members]
            target.reason += " " + ", ".join(m.text + " (" + m.outcome + ")" for m in group.members)
            if any(UNSAFE.search(m.text) for m in group.members):
                target.blocked = "Unsafe or sensitive context omitted"
        rank = (topic == "highlight", {Priority.REQUIRED: 0, Priority.UNSPECIFIED: 1,
                Priority.PREFERRED: 2}[req.priority], topic not in ("conflict", "below", "duration",
                "certification", "education", "proficiency"), -(1-group.lower), req.id)
        targets.append((rank, target))
    return [t for _, t in sorted(targets, key=lambda x: x[0])][:options.max_recommendations]


def context(target, ranked, scope, options):
    if target.blocked:
        raise ValueError(target.blocked)
    ctx = dict(context_id=uuid4().hex, requirement_id=target.req.id, requirement=target.req.text,
               priority=target.req.priority.value, relationship=target.req.relationship,
               focus=target.member, category=target.category, gap=target.reason, gap_category=target.label,
               constraints=target.constraints, evidence=target.evidence,
               scope=scope, guidance=[], instruction="Return identifiers only. No factual text.")
    ctx["eligible_highlight_ids"] = list(eligible(ctx))
    if target.topic == "partial":
        ctx["member_assessments"] = target.members
    omitted = 0
    for chunk, _ in ranked:
        ctx["guidance"].append({"id": chunk.id, "content": chunk.content})
        if len(json.dumps(ctx)) > options.context_chars:
            ctx["guidance"].pop()
            omitted += 1
    if not ctx["guidance"]:
        raise ValueError("Insufficient relevant context or budget")
    return ctx, omitted
