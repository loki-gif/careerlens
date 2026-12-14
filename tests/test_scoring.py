import json
from dataclasses import FrozenInstanceError, replace

import pytest

from src.analysis_service import analyze_texts
from src.cli import main
from src.config import AnalysisConfig, ScoringPolicy
from src.evaluate_documents import DurationFixture, ZeroEncoder, evaluate_documents
from src.evaluate_scoring import CONFIG, LABELS, cases, error, evaluate, fixture, invariants, values
from src.scoring import score_analysis


@pytest.mark.parametrize("options", [
    dict(required=0), dict(preferred=-1), dict(unspecified=float("inf")),
    dict(contextual=float("nan")), dict(mention_only=True), dict(learning_or_familiarity=1)])
def test_policy_validation(options):
    with pytest.raises(ValueError):
        ScoringPolicy(**options)


def test_custom():
    policy = ScoringPolicy(required=2, mention_only=0)
    with pytest.raises(FrozenInstanceError):
        policy.required = 4
    report = score_analysis(fixture("R Python D;P SQL M"), policy)
    assert report.assessable_alignment == pytest.approx(2/3)
    assert report.gaps[0].category == LABELS["M"]
    assert report.coverage_by_priority == {"REQUIRED": 1, "PREFERRED": 1, "UNSPECIFIED": None}


@pytest.mark.parametrize("case", cases("development") + cases("holdout"), ids=lambda case: case[0])
def test_scenarios(case):
    name, spec, *targets, labels = case
    result = fixture(spec)
    score = score_analysis(result)
    assert all(invariants(result, score).values())
    assert all(error(a, b) < 1e-12 for a, b in zip(values(score), targets, strict=True))
    assert sorted((g.requirement_id, g.member or "-", g.category) for g in score.gaps) == sorted(
        (rid, member, LABELS[tag]) for rid, member, tag in (label.split(":") for label in labels.split()))
    assert json.loads(json.dumps(result.to_dict(), allow_nan=False))


def test_progression():
    assert evaluate("development")["monotonic"]


def test_duplicate_scope():
    report = score_analysis(fixture("R Postgres D;R PostgreSQL D;P PostgreSQL|SQL DX;R SQL X"))
    assert report.requirement_count == 3
    assert report.contributions[0].requirement_ids == ["1", "2"]
    assert report.total_weight == 7
    assert any("overlap" in w for w in report.warnings)
    assert len([g for g in report.gaps if g.category == LABELS["R"]]) == 1


def test_conflicting_duplicates():
    report = score_analysis(fixture("R Go D;R Go N"))
    assert report.coverage == 0 and report.gaps[0].category == "MANUAL_REVIEW"


def test_missing_assessments():
    with pytest.raises(ValueError):
        AnalysisConfig(scoring=True)
    with pytest.raises(ValueError):
        score_analysis(analyze_texts("Skills\nSQL", "SQL", model=ZeroEncoder()))
    result = fixture("R Lua Y")
    result.results[0].members[0].constraints.clear()
    with pytest.raises(ValueError):
        score_analysis(result)
    result.results[0].members.clear()
    with pytest.raises(ValueError):
        score_analysis(result)


def test_incomplete_group():
    result = fixture("R Python+SQL DD")
    result.results[0].members.pop()
    report = score_analysis(result)
    assert values(report) == [None, 0, 0, 1]
    assert report.gaps[0].category == "MANUAL_REVIEW"


def test_service_and_external_boundary():
    provider = DurationFixture()
    result = analyze_texts("Projects\nPrivate\n- Built Python services for payroll.",
                           "Engineer\nRequired: 3 years of Python experience",
                           config=replace(CONFIG, extraction_mode="dynamic"),
                           model=ZeroEncoder(), provider=provider)
    assert list(provider.received.values()) == ["Engineer", "Required: 3 years of Python experience"]
    member = result.alignment.contributions[0].members[0]
    assert member.evidence_score == 1 and member.constraint_status == "UNVERIFIED"
    assert member.evidence_ids == ["E1"]
    assert result.alignment.assessable_alignment is None
    assert json.loads(json.dumps(result.to_dict()))["alignment"]["coverage"] == 0


def test_candidates_do_not_accumulate_or_use_similarity():
    result = analyze_texts("Projects\nLab\n- Built Python models.\nDemo\n- Wrote Python code for sales.",
                           "Required: Python", config=CONFIG, model=ZeroEncoder())
    assert result.alignment.assessable_alignment == 1
    assert len(result.alignment.contributions[0].members[0].evidence_ids) == 2
    for c in result.results[0].members[0].candidates:
        c.similarity = .99
    assert score_analysis(result) == result.alignment


def test_contradiction_and_manual_review():
    result = analyze_texts("Projects\nLab\n- Built Python models.\n- Never used Python.",
                           "Required: Python and communication", config=CONFIG, model=ZeroEncoder())
    assert result.alignment.coverage == 0
    assert {g.category for g in result.alignment.gaps} == {LABELS["F"], LABELS["H"]}


def test_cli(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr("src.semantic_matching._load_model", lambda _: ZeroEncoder())
    resume, job, out = [tmp_path / f for f in ("a.txt", "b.txt", "out.json")]
    resume.write_text("Skills\nSQL")
    job.write_text("Required: SQL")
    args = ["--resume", str(resume), "--job", str(job), "--scoring"]
    with pytest.raises(SystemExit):
        main(args)
    args += ["--matching-mode", "hybrid"]
    assert main(args) == 0
    printed = capsys.readouterr().out
    assert "Bounds 25.00% to 25.00%" in printed and LABELS["M"] in printed
    args += ["--format", "json", "--output", str(out)]
    assert main(args) == 0
    assert json.loads(out.read_text())["alignment"]["assessable_alignment"] == .25
    assert main(args) == 1


def test_documents():
    report = evaluate_documents()
    counts = report["counts"]
    assert counts["parsed"] == counts["documents"] == 78
    assert counts["attributed"] == counts["retrieved"] == counts["pairs"] == 39
    assert counts["qualification_agreement"] == counts["qualifications"] == 6
    assert counts["recovered"] >= 63
    assert counts["gap_agreement"] >= 36 and counts["score_agreement"] >= 36
    assert all(row[0] == "Cloud" and row[2] == "requirement extraction" for row in report["failures"])
