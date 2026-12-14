import json
from collections import Counter
from unittest.mock import Mock

import pytest

from src.analysis_service import analyze_texts
from src.cli import main
from src.config import AnalysisConfig
from src.evaluate_matching import quality_stats, retrieval
from src.exact_matching import find_terms
from src.hybrid_matching import hybrid_match
from src.schemas import JobRequirement, Priority, ResumeEvidence

CFG = AnalysisConfig(matching_mode="hybrid")


class Encoder:
    def __init__(self):
        self.calls = []

    def encode(self, texts):
        self.calls.append(texts)
        return [[1., 0.] for _ in texts]


def match(term, text, section="experience", **options):
    req = JobRequirement("R1", term, Priority.REQUIRED, **options)
    return hybrid_match([req], [ResumeEvidence(text, section, None, None)], CFG, Encoder())[0]


@pytest.mark.parametrize("term", ["C", "C++", "C#", ".NET", "Node.js", "R", "React Native",
                                  "Apache Airflow", "Power BI", "PostgreSQL", "SQL", "Python"])
def test_span(term):
    text = f"Implemented tools using {term}."
    hit, = find_terms(term.lower(), text)
    assert not hit.alias and text[hit.start:hit.end] == hit.text == term


@pytest.mark.parametrize("a,b", [("SQL", "NoSQL"), ("Java", "JavaScript"), ("React", "React Native"),
                                  ("C", "C++"), ("C", "C#"), ("R", "R&D"), ("C", "Vitamin C"),
                                  ("Docker", "Kubernetes"), ("Node.js", "NodeXjs"), (".NET", "internet"),
                                  ("R", "Rust"), ("Go", "ready to go"), ("C", "macros")])
def test_separation(a, b):
    assert not find_terms(a, b)
    # Even a perfect fake cosine score cannot establish use.
    member, = match(a, b).members
    assert member.outcome == "NO_EVIDENCE_RETRIEVED"
    assert member.candidates[0].method == "SEMANTIC"


@pytest.mark.parametrize("alias,name", [("Postgres", "PostgreSQL"), ("Amazon Web Services", "AWS"),
                                        ("EDA", "Exploratory Data Analysis")])
def test_alias(alias, name):
    assert find_terms(alias, name)[0].alias and find_terms(name, alias)[0].alias
    assert match(name, f"Built services with {alias}.").outcome == "SUPPORTED"


@pytest.mark.parametrize("term,text,level", [
    ("Docker", "No experience with Docker.", "NEGATED"),
    ("Python", "Developed machine learning models using Python.", "DEMONSTRATED"),
    ("Python", "Currently learning Python.", "LEARNING_OR_FAMILIARITY"),
    ("AWS", "Familiar with AWS fundamentals.", "LEARNING_OR_FAMILIARITY"),
    ("Kubernetes", "Interested in Kubernetes.", "LEARNING_OR_FAMILIARITY"),
    ("Java", "Worked alongside a team that used Java.", "CONTEXTUAL"),
    ("PostgreSQL", "The system supports PostgreSQL.", "CONTEXTUAL"),
    ("MongoDB", "Migrated from MongoDB to PostgreSQL.", "DEMONSTRATED"),
    ("PostgreSQL", "Migrated from MongoDB to PostgreSQL.", "DEMONSTRATED"),
    ("TensorFlow", "Developed a solution without using TensorFlow.", "NEGATED"),
    ("Python", "Experienced in Python but not Java.", "CONTEXTUAL"),
    ("Java", "Experienced in Python but not Java.", "NEGATED"),
    ("Python", "Built services with Python without using Java.", "DEMONSTRATED"),
    ("Java", "Built services with Python without using Java.", "NEGATED"),
])
def test_scope(term, text, level):
    assert match(term, text).members[0].evidence_quality == level


def test_batch_and_sources():
    model = Encoder()
    result = analyze_texts("Projects\nForecast\n- Built Python pipelines for sales.\n"
                           "- Built Python pipelines for sales.\nWork Experience\nIntern\n"
                           "- Built Python pipelines for sales.\nSkills\nPython",
                           "Required: Python and SQL", config=CFG, model=model)
    assert len(model.calls) == 2
    assert result.metadata.unique_evidence_count == 3
    member = result.results[0].members[0]
    assert len(member.candidates) == 3
    assert [c.assessment.quality for c in member.candidates] == ["DEMONSTRATED"]*2 + ["MENTION_ONLY"]
    assert all(c.method == "HYBRID" for c in member.candidates)
    assert {r.source_title for r in result.evidence} == {"Forecast", "Intern", None}
    assert json.loads(json.dumps(result.to_dict()))["metadata"]["matching_mode"] == "hybrid"


def test_lexical_union():
    model = Mock()
    model.encode.side_effect = [[[1, 0]], [[0, 1], [1, 0], [0, 1]]]
    req = JobRequirement("R1", "AWS", Priority.PREFERRED)
    records = [ResumeEvidence(text, "projects", None, None) for text in
               ["Deployed software on AWS.", "Discussed cloud service.", "Configured Amazon Web Services."]]
    candidates = hybrid_match([req], records, CFG, model)[0].members[0].candidates
    assert [c.method for c in candidates] == ["EXACT", "ALIAS", "SEMANTIC"]
    assert candidates[0].similarity == 0


@pytest.mark.parametrize("rel,expected", [("ANY_OF", "SUPPORTED"), ("ALL_OF", "PARTIALLY_SUPPORTED")])
def test_group(rel, expected):
    group = match("group", "Developed web apps using Python.", skills=("Python", "SQL"), relationship=rel)
    assert [m.outcome for m in group.members] == ["SUPPORTED", "NO_EVIDENCE_RETRIEVED"]
    assert group.outcome == expected


def test_no_guess():
    assert match("one and two", "Built one test case.", relationship="ALL_OF").outcome == "NOT_ASSESSABLE"


@pytest.mark.parametrize("category,term,text,attr,status", [
    ("EXPERIENCE", "Python", "Built Python scripts for payroll.", {"duration":"3+ years"}, "UNVERIFIED"),
    ("EXPERIENCE", "Python", "3 years of Python experience.", {"duration":"3 years"}, "MET"),
    ("EXPERIENCE", "Python", "Managed vendors for 5 years and used Python.", {"duration":"3 years"}, "UNVERIFIED"),
    ("TECHNICAL_SKILL", "DAX", "Created DAX measures for sales.", {"proficiency":"Advanced"}, "UNVERIFIED"),
    ("CERTIFICATION", "AWS Certified Solutions Architect", "Used AWS for deployments.", {}, "UNVERIFIED"),
    ("CERTIFICATION", "CISSP", "Earned CISSP in 2024.", {}, "MET"),
    ("EDUCATION", "BSc", "Pursuing a BSc in mathematics.", {}, "ONGOING"),
    ("EDUCATION", "BSc", "Completed a BSc in mathematics.", {}, "COMPLETED"),
    ("EDUCATION", "BSc", "BSc in mathematics.", {}, "UNKNOWN"),
])
def test_constraints(category, term, text, attr, status):
    result = match(term, text, category=category, **attr)
    assert result.members[0].constraints[0].status == status
    assert (result.outcome == "SUPPORTED") == (status in {"COMPLETED", "MET"})


@pytest.mark.parametrize("mode", ["dynamic", "auto"])
def test_job_only(mode):
    provider = Mock(model="fixture")
    provider.name = "fake"
    provider.extract.return_value = {"requirements": [
        dict(line=1, skills=["Rust", "Go"], relationship="ANY_OF", category="TECHNICAL_SKILL",
             priority="REQUIRED", duration=None, proficiency=None)]}
    result = analyze_texts("Projects\nPrivate\n- Built tools in Rust.", "Required: Rust or Go",
                           config=AnalysisConfig(matching_mode="hybrid", extraction_mode=mode),
                           provider=provider, model=Encoder())
    provider.extract.assert_called_once_with({1: "Required: Rust or Go"})
    assert result.results[0].outcome == "SUPPORTED"


@pytest.mark.parametrize("mode", ["hybrid", "semantic"])
def test_cli(mode, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("src.semantic_matching._load_model", lambda _: Encoder())
    resume, job = tmp_path/"r.txt", tmp_path/"j.txt"
    resume.write_text("Projects\nPipe\n- Built services in Python.")
    job.write_text("Python")
    assert main(["--resume", str(resume), "--job", str(job), "--matching-mode", mode]) == 0
    out = capsys.readouterr().out
    assert mode in out and "Pipe" in out
    assert ("DEMONSTRATED" in out) == (mode == "hybrid")


def test_metrics():
    stats = retrieval(["E1", "E2", "E3"], {"E2", "E3"}, 3)
    assert stats["rr"] == .5 and stats["ap"] == pytest.approx(7/12)
    assert retrieval([], set(), 3)["positives"] == 0
    stats = quality_stats(Counter({("NEGATED", "DEMONSTRATED"):1, ("DEMONSTRATED", "DEMONSTRATED"):2}))
    assert stats["per_class"]["DEMONSTRATED"]["precision"] == .66667
    assert stats["false_positive_demo_rate"] == 1


def test_training_is_not_project_evidence():
    result = analyze_texts("Projects\nDemo\n- Built Java models.\nTraining\nPython",
                           "Python", config=CFG, model=Encoder())
    assert result.evidence[-1].section == "training"
    member = result.results[0].members[0]
    assert member.evidence_quality == "LEARNING_OR_FAMILIARITY"
    assert member.outcome == "MENTION_ONLY"


def test_contradictions_need_review():
    group = match("Python", "Built tools with Python but no Python experience.")
    assert group.outcome == "NOT_ASSESSABLE"


def test_short_practical_and_qualified_limit():
    assert match("Python", "Built Python models.").outcome == "SUPPORTED"
    assert match("Python", "Less than 3 years of Python experience.", duration="3 years").outcome == "NOT_ASSESSABLE"


def test_unknown_matching_config():
    with pytest.raises(ValueError):
        AnalysisConfig(matching_mode="both")
    with pytest.raises(ValueError):
        AnalysisConfig(hybrid_min_similarity=1.1)


def test_empty_input_skips_encoder():
    encoder = Encoder()
    result = analyze_texts("Skills", "Python", config=CFG, model=encoder)
    assert not encoder.calls
    assert result.results[0].outcome == "NO_EVIDENCE_RETRIEVED"
