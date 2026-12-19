"""Read-only closure check for saved Phase 9 measurements. No model or network."""
import json
from collections import Counter
from hashlib import sha256

from backend.app.main import app
from src.learning import catalog
from src.roadmap import Plan, progress
from .evaluate9 import ROOT, integrity


def read(name):
    return json.loads((ROOT / name).read_bytes())


def verify():
    assert app.openapi() == json.loads((ROOT.parents[1] / "docs/openapi.json").read_bytes())
    assert read("datasets/frozen.json")["data"] == (ROOT.parents[1] / "scripts/cases9.txt").read_text(encoding="utf8")
    assert read("knowledge_base/catalog.json") == [r.model_dump() for r in catalog().nodes.values()]
    browser = read("reports/nlp-browser.json")["msedge"]
    assert browser["status"] == "passed" and len(browser["steps"]) == 12
    assert len(browser["axe"]) == 6 and not any(browser["axe"].values())
    assert not (ROOT / "reports/calls.log").read_bytes()
    for name in ("practice", "tracked", "outdated"):
        for width in (1440, 1024, 768, 375):
            assert (ROOT / f"screenshots/{name}-{width}.png").stat().st_size > 0

    counts = Counter()
    for i in range(10):
        plan = Plan.model_validate(read(f"roadmaps/{i}.json"))
        prefs = plan.preferences
        assert plan.fingerprint == sha256(prefs.model_dump_json().encode()).hexdigest()
        split = "development" if i < 5 else "holdout"
        case = read(f"{split}/{i}.json")
        assert prefs.role == case["role"] and case["actual"] == case["expected"]
        assert plan.revision == 0 and progress(plan).completed == 0
        required = {r for goal in plan.goals if goal.disposition == "schedule" for r in goal.requirements}
        order = {k: -1 for k in plan.assumed}
        hours = Counter()
        assert len({t.id for t in plan.tasks}) == len(plan.tasks)
        for position, task in enumerate(plan.tasks):
            assert task.requirements and set(task.requirements) <= required
            assert 1 <= task.week <= prefs.weeks
            hours[task.week] += task.hours
            order[task.milestone] = position
        assert all(h <= prefs.hours for h in hours.values())
        for lesson in plan.resources:
            first = next(j for j, t in enumerate(plan.tasks) if t.milestone == lesson.id)
            assert all(order[k] < first for k in lesson.requires)
            assert sum(t.hours for t in plan.tasks if t.milestone == lesson.id) == lesson.hours
            counts["prerequisites"] += len(lesson.requires)
            counts["projects"] += int(lesson.id == "portfolio")
        counts.update(plans=1, sessions=len(plan.tasks), weeks=prefs.weeks, materials=len(plan.resources))
        if i == 0:
            assert hours == {1: 5, 2: 5, 3: 5, 4: 5}
            assert {"sql", "cli", "ticket", "py", "portfolio", "logs"} <= order.keys()
    assert integrity() == read("diagnostics/integrity.json")["files"]
    print(dict(counts))


if __name__ == "__main__":
    verify()
