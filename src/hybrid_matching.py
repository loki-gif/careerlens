"""Local exact/alias union with member-level semantic retrieval."""
import re

from .evidence_quality import assess, LEVELS, REVIEW
from .exact_matching import find_terms
from .qualifications import check
from .schemas import EvidenceAssessment, EvidenceCandidate, MemberMatchResult, RequirementResult
from .semantic_matching import SemanticMatcher

NONE = "NO_EVIDENCE_RETRIEVED"
UNKNOWN = "NOT_ASSESSABLE"


# Retrieval alone confers no credit. Only explicit activities below can support a competency.
RELATED = {
    "sql": ("PostgreSQL", "Postgres", "MySQL"),
    "code repositories": ("GitHub", "GitLab", "Bitbucket", "Git"),
    "relational database concepts": ("PostgreSQL", "MySQL"),
    "database operations": ("SQL",),
    "version control": ("Git", "Subversion"),
    "performance monitoring": ("Prometheus", "Grafana"),
    "ticketing systems": ("Jira", "ServiceNow", "Zendesk"),
    "spreadsheets": ("Excel", "Google Sheets"),
}


# Whole personal action statements, deliberately narrower than co-occurrence.
ACTIVITIES = {
    "version control": r"used Git to (?:manage|create) branches and merge (?:code )?changes",
    "code repositories": (r"(?:(?:created|maintained|created and maintained|collaborated on) "
                          r"(?:source code |code )?(?:repositories|a repository) (?:on|via) (?:GitHub|GitLab|Bitbucket)"
                          r"|(?:created|maintained|collaborated on) (?:GitHub|GitLab|Bitbucket) repositories)"),
    "ticketing systems": r"(?:resolved|closed|triaged) (?:support )?tickets in (?:Jira|ServiceNow|Zendesk)",
    "spreadsheets": r"(?:built|created|wrote) (?:Excel|Google Sheets) (?:formulas|pivot tables|spreadsheets)",
    "performance monitoring": r"monitored (?:latency|throughput|response times) (?:using|with) (?:Grafana dashboards|Prometheus)",
    "database operations": r"(?:updated|deleted|inserted) (?:database )?(?:rows|records) using SQL",
    "relational database concepts": r"designed (?:PostgreSQL|MySQL) schemas with foreign keys",
}


def practical(member, record):
    pattern = ACTIVITIES.get(member.casefold())
    return (pattern and record.section in ("projects", "experience")
            and re.fullmatch(rf"(?:I )?(?:{pattern})(?: for (?!practice\b|training\b|learning\b|coursework\b|demonstration\b)[a-z]+)?\.?",
                             record.evidence.strip(), re.I))


def related_context(member, record):
    if record.section not in ("projects", "experience", "skills"):
        return None
    for term in RELATED.get(member.casefold(), ()):
        if find_terms(term, record.evidence, record.section):
            return term
    return None


def rank(candidate, evidence):
    record = evidence[int(candidate.evidence_id[1:])-1]
    return (not candidate.hits and candidate.method != "ACTIVITY", candidate.method == "SEMANTIC", LEVELS.index(candidate.assessment.quality),
            record.section not in ("projects", "experience", "certifications", "education"),
            -candidate.similarity, candidate.evidence_id)


def candidates_for(member, req, records, scores, config):
    candidates = []
    for index, (record, score) in enumerate(zip(records, scores, strict=True), 1):
        hits = find_terms(member, record.evidence, record.section)
        semantic = float(score) >= config.hybrid_min_similarity
        related = None if hits else related_context(member, record)
        if not hits and not semantic and not related:
            continue
        method = "SEMANTIC"
        explanation = "Cosine similarity passed the retrieval threshold."
        if hits:
            lexical = "ALIAS" if all(h.alias for h in hits) else "EXACT"
            method = "HYBRID" if semantic else lexical
            explanation = f"{lexical.title()} wording found" + (
                " and semantic threshold met." if semantic else " below semantic threshold.")
        compatibility = [h for h in hits if re.match(r"[- \u2010\u2011]compatible\b",record.evidence[h.end:],re.I)]
        if compatibility:
            hits = [h for h in hits if h not in compatibility]
        if compatibility and not hits:
            method = "RELATED"
            explanation = "Compatibility reference only."
            assessment = EvidenceAssessment("INSUFFICIENT","COMPATIBILITY",
                                            "A compatible product does not establish native experience.")
        elif (related or hits) and practical(member, record):
            method = "ACTIVITY"
            explanation = f"Explicit activity with {related or hits[0].text} supports the broader competency."
            assessment = EvidenceAssessment("DEMONSTRATED", "APPLIED_ACTIVITY", explanation)
        elif related:
            method = "RELATED"
            explanation = f"Related context via {related}."
            assessment = EvidenceAssessment("INSUFFICIENT","RELATED_CONTEXT",
                                            "Inspect the source. Related technology cannot verify this requirement.")
        else:
            assessment = assess(record, hits[0] if hits else None, req.category)
        if any(assess(record, h, req.category).quality != assessment.quality for h in hits[1:]):
            assessment = EvidenceAssessment("INSUFFICIENT", "MIXED", "Repeated mentions differ in scope.")
        candidates.append(EvidenceCandidate(f"E{index}", method, float(score), hits, assessment, explanation))
    return sorted(candidates, key=lambda c: rank(c, records))[:config.top_k]


def member_result(member, req, records, scores, config):
    candidates = candidates_for(member, req, records, scores, config)
    constraints = check(req, member, candidates, records)
    quality = candidates[0].assessment.quality if candidates else "INSUFFICIENT"
    positive = [c for c in candidates if (c.hits or c.method == "ACTIVITY") and c.assessment.quality not in ("NEGATED", "INSUFFICIENT")]
    related_only = not positive and any(c.method == "RELATED" for c in candidates)
    denied = any(c.assessment.quality == "NEGATED" for c in candidates)
    if any(c.assessment.reason == "MIXED" for c in candidates):
        outcome, reason = UNKNOWN, "Review conflicting mentions within a statement."
    elif req.method in ("local_rule","local_taxonomy","reconciled") and req.category=="OTHER":
        outcome, reason = UNKNOWN, "Administrative eligibility needs manual verification."
    elif req.category in REVIEW:
        outcome, reason = UNKNOWN, f"{req.category}: review the behavior and scope manually."
    elif any(q.status not in ("MET", "COMPLETED") for q in constraints):
        outcome = UNKNOWN
        if any(q.status == "BELOW" for q in constraints):
            reason = "A stated qualification falls below the requested minimum."
        else:
            reason = ("Skill evidence retrieved." if positive else
                      "Related context only." if related_only else "No affirmative evidence retrieved.")
            reason += " Unverified: " + ", ".join(q.kind for q in constraints
                                                   if q.status not in ("MET", "COMPLETED")) + "."
    elif denied and positive:
        outcome, reason = UNKNOWN, "Positive and negative claims need reconciliation."
    elif req.category == "EXPERIENCE" and not req.duration:
        outcome, reason = UNKNOWN, "Experience scope requires manual review."
    elif quality == "DEMONSTRATED" or (req.duration and any(q.status == "MET" for q in constraints)):
        outcome, reason = "SUPPORTED", "Direct application or explicit qualification claimed."
    elif positive:
        outcome, reason = "MENTION_ONLY", "Related mention without sufficient application evidence."
    elif related_only:
        outcome, reason = NONE, "Related context only. The tool reference does not establish the requested activity."
    else:
        outcome, reason = NONE, "No affirmative support retrieved under the current configuration."
    return MemberMatchResult(member, candidates, quality, constraints, outcome, reason)


def aggregate(relation, members):
    if not members or (relation != "SINGLE" and len(members) < 2):
        return UNKNOWN, "Logical members are incomplete."
    if relation == "SINGLE" and len(members) == 1:
        return members[0].outcome, members[0].explanation
    if relation not in ("ALL_OF", "ANY_OF"):
        return UNKNOWN, "Ambiguous relationship."
    supported = [m.text for m in members if m.outcome == "SUPPORTED"]
    if supported and (relation == "ANY_OF" or len(supported) == len(members)):
        return "SUPPORTED", "Supported through " + ", ".join(supported) + "."
    if supported:
        return "PARTIALLY_SUPPORTED", "Only these mandatory members have support: " + ", ".join(supported)
    if any(m.outcome == UNKNOWN for m in members):
        return UNKNOWN, "Review unresolved members."
    if any(m.outcome == "MENTION_ONLY" for m in members):
        return "MENTION_ONLY", "No member has sufficient application evidence."
    return NONE, "No affirmative evidence retrieved for any member."


def hybrid_match(requirements, records, config, model=None):
    records = list(dict.fromkeys(records))
    groups = [r.skills or ((r.text,) if r.relationship == "SINGLE" else ()) for r in requirements]
    # A duty can contain a narrow exact identity. Keep the action for semantic retrieval.
    def query(req, term):
        if req.method in ("dynamic","local_taxonomy","local_rule","reconciled") and req.category == "RESPONSIBILITY" and req.source_text:
            return req.source_text
        return term

    queries = list(dict.fromkeys(query(req, term) for req, terms in zip(requirements, groups)
                                 for term in terms))
    matrix = {}
    if queries and records:
        matcher = SemanticMatcher(config=config, model=model)
        matrix = dict(zip(queries, matcher.matrix(queries, [r.evidence for r in records]), strict=True))
    results = []
    for req, terms in zip(requirements, groups, strict=True):
        members = [member_result(t, req, records, matrix.get(query(req, t), []), config) for t in terms]
        outcome, reason = aggregate(req.relationship, members)
        results.append(RequirementResult(req, [], members, outcome, reason))
    return results
