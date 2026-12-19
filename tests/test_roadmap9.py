import pytest
from scripts.evaluate83 import CONFIG
from src.analysis_service import analyze_texts
from src.evaluate_documents import ZeroEncoder
from src.roadmap import Preferences, generate, progress


def build(job, resume="Skills\nHTML", **options):
    result = analyze_texts(resume, "Required:\n"+job, config=CONFIG, model=ZeroEncoder())
    original = result.to_dict()
    plan = generate(result, 0, Preferences(**options), "test")
    assert result.to_dict() == original
    assert plan == generate(result, 0, Preferences(**options), "test")
    return plan


@pytest.mark.parametrize("prefs", [dict(weeks=3), dict(weeks=4.), dict(hours=0), dict(hours=21),
                                   dict(hours=True), dict(level="expert"), dict(extra=True)])
def test_bounds(prefs):
    with pytest.raises(ValueError):
        Preferences(**prefs)


def test_dependency_schedule():
    p = build("Kubernetes\nPreferred:\nDocker", hours=2, weeks=8)
    assert [r.id for r in p.resources][:2] == ["docker", "kube"]
    assert p.resources[-1].id == "portfolio"
    assert [g.priority for g in p.goals] == ["REQUIRED", "PREFERRED"]
    for w in range(1, 9):
        assert sum(t.hours for t in p.tasks if t.week == w) <= 2
    assert all(t.requirements and t.week <= 8 for t in p.tasks)
    assert not build("Kubernetes", hours=1, weeks=2).tasks
    assert build("Docker\nKubernetes", choices={"Docker":"defer"}).tasks == []


def test_logic_and_grounding():
    applied = "Projects\nLab\n- Built Python services for invoices."
    assert not build("Python or Java", applied).goals
    assert [g.skill for g in build("Python and SQL", applied).goals] == ["SQL"]
    assert [g.skill for g in build("Python or Bash", "Skills\nPython").goals] == ["Python"]
    assert build("Python or Bash", choices={"Bash":"prefer"}).goals[0].skill == "Bash"
    assert not build("Python", choices={"Python":"know"}).tasks
    assert len(build("SQL\nSQL").goals) == 1
    with pytest.raises(ValueError):
        build("Java", choices={"Python":"begin"})


def test_distinctions():
    assert build("Kafka", "Projects\nLab\n- Used Kafka-compatible Redpanda.").goals[0].kind == "RELATED_EXPERIENCE"
    assert build("Excellent knowledge of SQL").goals[0].kind == "QUALIFICATION_UNVERIFIED"
    context = build("Python", "Experience\nIntern\n- Experience with Python.")
    assert context.goals[0].kind == "DOCUMENTATION_GAP" and not context.tasks
    p = build("SQL")
    assert progress(p).remaining == len(p.tasks)
    assert p.resources[0].check and p.resources[0].deliverable
    with pytest.raises(ValueError):
        type(p).model_validate({**p.model_dump(), "resources":[]})

def test_protect_core_from_optional_depth():
    p = build("Excellent knowledge of SQL\nTicketing systems\nCommand-line tools", "Skills\nSQL", weeks=2, hours=5)
    keys = {r.id for r in p.resources}
    assert {"sql", "ticket", "cli"} <= keys and "queries" not in keys
    assert any("extension deferred" in g.reason for g in p.goals)


def test_manual_and_examples():
    from scripts.evaluate83 import jobs
    job = next(jobs("development"))[1]
    result = analyze_texts("Skills\nPython", job, config=CONFIG, model=ZeroEncoder())
    plan = generate(result, 0, Preferences(), "test")
    manual, = [g for g in plan.goals if g.kind=="ADMINISTRATIVE_REVIEW"]
    assert manual.disposition=="review"
    assert all(not set(manual.requirements).intersection(t.requirements) for t in plan.tasks)
    assert len({"Python","Perl","PHP","Bash"}.intersection(g.skill for g in plan.goals)) == 1
    assert all(g.priority=="PREFERRED" for g in plan.goals if g.skill=="Jira")


def test_certification_is_not_an_exercise():
    from types import SimpleNamespace
    from src.roadmap import classify
    for category in ("CERTIFICATION","EDUCATION","EXPERIENCE"):
        kind, _, review = classify(SimpleNamespace(category=category), None)
        assert kind == "QUALIFICATION_UNVERIFIED" and review

def test_do_not_replace_an_explicit_advanced_requirement_with_its_prerequisite():
    p = build("Docker Compose", weeks=2, hours=2)
    assert p.goals[0].lesson == "compose" and p.goals[0].disposition == "defer"
    assert not p.tasks


def test_required_exercises_beat_optional_project():
    p = build("SQL and Python", weeks=2, hours=3)
    assert {x.id for x in p.resources} == {"sql", "py"}

def test_project_preference_before_optional_extras():
    job = "Python and SQL\nPreferred:\nLog analysis"
    assert build(job, weeks=2, hours=4).resources[-1].id == "portfolio"
    assert build(job, weeks=2, hours=4, format="practice").resources[-1].id == "logs"
