import pytest

from scripts.evaluate83 import CONFIG
from src.hybrid_matching import member_result
from src.schemas import JobRequirement, Priority, ResumeEvidence, ScoringPolicy
from src.scoring import _member


def match(term, text, section="projects", level=None):
    req = JobRequirement("R", term, Priority.REQUIRED, category="TECHNICAL_SKILL", proficiency=level)
    return member_result(term, req, [ResumeEvidence(text, section, None, None)], [.8], CONFIG)


@pytest.mark.parametrize("term,text", [
    ("version control", "Used Git to manage branches and merge code changes."),
    ("code repositories", "Created and maintained repositories on GitHub."),
    ("code repositories", "Collaborated on source code repositories via GitLab."),
    ("spreadsheets", "Created Excel pivot tables."),
    ("database operations", "Updated records using SQL."),
    ("relational database concepts", "Designed PostgreSQL schemas with foreign keys."),
    ("performance monitoring", "Monitored response times with Prometheus."),
    ("ticketing systems", "Closed tickets in Jira."),
])
def test_activity(term, text):
    m = match(term, text)
    assert m.outcome == "SUPPORTED" and m.candidates[0].method == "ACTIVITY"
    assert bool(m.candidates[0].hits) == (term.lower() in text.lower())
    assert match(term, text, level="Advanced").constraints[0].status == "UNVERIFIED"
    for prefix in ("Never ", "Team ", "Learning: ", "Observed: "):
        assert match(term, prefix + text).outcome != "SUPPORTED"
    assert match(term, text, "training").outcome != "SUPPORTED"


@pytest.mark.parametrize("term,text", [
    ("code repositories", "Configured GitHub Actions pipelines."),
    ("code repositories", "GitHub"), ("code repositories", "Git"),
    ("version control", "Git"), ("SQL", "Queried PostgreSQL views."),
    ("command-line tools", "Used Docker infrastructure."),
    ("Kafka", "Used Kafka-compatible Redpanda."),
    ("ticketing systems", "Jira"), ("Python", "Built Flask services."),
])
def test_unsupported(term, text):
    m = match(term, text, "skills" if " " not in text else "experience")
    assert m.outcome == "NO_EVIDENCE_RETRIEVED"
    assert m.evidence_quality == "INSUFFICIENT"


def test_limits():
    for text, section, expected in [("Basic SQL", "skills", "BELOW"), ("Basic SQL", "training", "UNVERIFIED"),
                                    ("SQL", "skills", "UNVERIFIED"), ("Advanced SQL", "skills", "MET")]:
        m = _member(match("SQL", text, section, "Advanced"), ScoringPolicy())
        assert m.constraint_status == expected
        assert (m.lower, m.upper) == {"BELOW": (0, 0), "UNVERIFIED": (0, 1), "MET": (.25, .25)}[expected]
