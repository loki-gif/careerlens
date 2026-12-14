"""Heuristic attribution of claims, never independent verification."""
import re

from .schemas import EvidenceAssessment

LEVELS = ("DEMONSTRATED", "CONTEXTUAL", "MENTION_ONLY", "LEARNING_OR_FAMILIARITY",
          "NEGATED", "INSUFFICIENT")
ACTION = re.compile(
    r"\b(?:built|created|implemented|developed|deployed|integrated|wrote|configured|"
    r"orchestrated|migrated|trained|optimized|analysed|analyzed|performed|automated|"
    r"maintained|designed|tested|processed|debugged|refactored|used|managed|delivered)\b", re.I)
BOUNDARY = re.compile(r"[,;.!?]\s+|\b(?:but|however|whereas|although|yet)\b|"
                      r"\band\s+(?=(?:I\s+)?(?:used|built|developed|implemented|deployed|not|no)\b)", re.I)
NEGATIVE = re.compile(r"\b(?:no|never|not(?! only)|without|lack(?:s|ing)?|instead of|except|"
                      r"neither|nor|haven't|didn't|cannot|can't|unfamiliar with)\b", re.I)
LEARNING = re.compile(r"\b(?:learning|learner|studying|pursuing|training|interested in|"
                      r"familiar(?:ity)? with|exposure to|beginner|basic|preparing for|"
                      r"enrolled|in progress|aspiring|planning to|hope to|exploring|coursework)\b", re.I)
CREDENTIALS = ("EDUCATION", "CERTIFICATION")
REVIEW = ("SOFT_SKILL", "RESPONSIBILITY", "DOMAIN_KNOWLEDGE")


def clause(text, hit):
    left, right = 0, len(text)
    for boundary in BOUNDARY.finditer(text):
        if boundary.end() <= hit.start:
            left = boundary.end()
        elif boundary.start() >= hit.end:
            right = boundary.start()
            break
    return text[left:hit.start], text[hit.end:right]


def assess(record, hit, category):
    text = record.evidence
    if not hit:
        return EvidenceAssessment("INSUFFICIENT", "SIMILAR_ONLY",
                                  "Related wording alone cannot establish use.")
    before, after = clause(text, hit)
    context = before + " " + after
    if NEGATIVE.search(before) or re.match(
            r"^\s*(?:(?:is|was|has|have|experience|knowledge|skills?)\s+)*(?:not|never|none|absent)\b", after, re.I):
        return EvidenceAssessment("NEGATED", "DENIED", "The clause denies or excludes this term.")
    exposure = re.sub(r"\b(?:machine|deep|reinforcement|transfer|supervised|unsupervised) learning\b", "", before, flags=re.I)
    if record.section == "training" or LEARNING.search(exposure) or re.match(
            r"^\s*(?:fundamentals|training|course|in progress|beginner|exam prep|student)\b", after, re.I):
        return EvidenceAssessment("LEARNING_OR_FAMILIARITY", "LIMITED", "Learning or limited exposure only.")
    if category in CREDENTIALS:
        if re.search(r"\b(?:graduated|completed|earned|obtained|awarded|received|holds?|passed)\b", context, re.I):
            return EvidenceAssessment("DEMONSTRATED", "AWARDED", "Explicit completion or award claimed.")
        return EvidenceAssessment("CONTEXTUAL", "STATUS_UNKNOWN", "Credential named without confirmed completion.")
    if record.section == "skills":
        return EvidenceAssessment("MENTION_ONLY", "SKILL_LIST", "Listed skill without application evidence.")
    if re.search(r"\b(?:team|colleague|system|platform|company|alongside|assisted|observed)\b", before, re.I) and (
            not ACTION.search(before) or re.search(r"\b(?:alongside|team (?:used|built|developed)|team that|observed|assisted)\b", before, re.I)):
        return EvidenceAssessment("CONTEXTUAL", "ATTRIBUTION", "The team's or system's use may not be personal.")
    if re.search(r"\b(?:maybe|possibly|unclear)\b", context, re.I):
        return EvidenceAssessment("INSUFFICIENT", "VAGUE", "The statement is tentative.")
    if category in REVIEW:
        return EvidenceAssessment("CONTEXTUAL", "REVIEW", "Review the described behavior against the duty or skill.")
    concrete = len((before + " term " + after).split()) >= 4 or (
        re.search(r"\b(built|developed|wrote|implemented|deployed|created)\b", before, re.I)
        and re.search(r"\w+", after))
    if (ACTION.search(before) and concrete
            and record.section not in ("training", "certifications")):
        return EvidenceAssessment("DEMONSTRATED", "ACTION", "An action describes application of the named term.")
    if record.section in ("experience", "projects", "education", "training") or re.search(
            r"\b(?:experience[d]?|proficien\w*|advanced|expert|years?|months?)\b", context, re.I):
        return EvidenceAssessment("CONTEXTUAL", "CONTEXT", "Context is present but practical use is unclear.")
    return EvidenceAssessment("MENTION_ONLY", "NAMED", "Named without a concrete application.")
