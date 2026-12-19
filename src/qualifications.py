"""Evaluate only local, explicitly linked claims. Durations are never summed."""
import re

from .evidence_quality import clause
from .schemas import QualificationAssessment

NUM = r"\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten"
PERIOD = rf"(?P<n>{NUM})\+?\s+(?P<unit>years?|yrs?|months?)"
WORDS = "zero one two three four five six seven eight nine ten".split()


def months(match):
    value = match["n"].lower()
    count = WORDS.index(value) if value in WORDS else float(value)
    return count if match["unit"].lower().startswith("month") else count * 12


def below_level(target, text, hit):
    # Only an isolated self-rating. Never rank training, goals or ambiguous adjectives.
    ranks = {"beginner": 0, "basic": 0, "intermediate": 1, "advanced": 2, "expert": 3}
    rating = text[:hit.start].strip().casefold()
    if (not text[hit.end:].strip(" .") and rating in ranks
            and ranks[rating] < ranks.get(target.casefold(), -1)):
        return rating


def check(req, member, candidates, evidence):
    constraints = []
    if req.duration:
        constraints.append(QualificationAssessment("duration", req.duration, "UNVERIFIED"))
    if req.proficiency:
        constraints.append(QualificationAssessment("proficiency", req.proficiency, "UNVERIFIED"))
    if req.category in ("EDUCATION", "CERTIFICATION"):
        constraints.append(QualificationAssessment(req.category.lower(), member, "UNVERIFIED"))

    for result in constraints:
        for c in candidates:
            if not c.hits or c.assessment.quality in ("NEGATED", "INSUFFICIENT"):
                continue
            text = evidence[int(c.evidence_id[1:])-1].evidence
            hit = c.hits[0]
            before, after = clause(text, hit)
            if result.kind in ("education", "certification"):
                if c.assessment.reason == "AWARDED":
                    result.status = "COMPLETED" if result.kind == "education" else "MET"
                elif result.kind == "education":
                    result.status = "ONGOING" if c.assessment.reason == "LIMITED" else "UNKNOWN"
                else:
                    continue
                result.observed = hit.text
            elif (result.kind == "proficiency" and evidence[int(c.evidence_id[1:])-1].section == "skills"
                  and (lower := below_level(req.proficiency, text, hit))):
                result.status, result.observed = "BELOW", lower
            elif c.assessment.quality == "LEARNING_OR_FAMILIARITY":
                continue
            elif result.kind == "duration":
                target = re.fullmatch(PERIOD, req.duration, re.I)
                period = re.search(rf"\b{PERIOD}\s+(?:(?:of|experience|in|with|using)\s+)*$", before, re.I)
                if not period:
                    period = re.match(rf"\s+(?:for\s+)?{PERIOD}\b", after, re.I)
                if period and re.search(r"(?:less than|under|up to|[-–])\s*$", before[:period.start()], re.I):
                    continue
                if not period or not target:
                    continue
                result.status = "MET" if months(period) >= months(target) else "BELOW"
                result.observed = period.group().strip()
            else:
                level = re.escape(req.proficiency)
                if not (re.search(rf"\b{level}\s+(?:(?:in|with)\s+)?$", before, re.I)
                        or re.match(rf"\s+{level}\b", after, re.I)):
                    continue
                result.status, result.observed = "MET", req.proficiency
            result.evidence_id = c.evidence_id
            if result.status in ("MET", "COMPLETED"):
                break
    return constraints
