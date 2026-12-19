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
