"""Run offline from the repo root. Preserve earlier baselines, including Phase 8.3.1."""
import json
import os
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter
from unittest.mock import patch

from . import evaluate83 as old, evaluate831 as parsing, verify83
from src.learning import catalog, Catalog, KB, GRAPH
from src.roadmap import generate, progress, objectives, Preferences, POLICY
from src.taxonomy import norm

ROOT = Path("outputs/phase9")
TIMES = defaultdict(list)


def save(path, obj):
    target = ROOT/path
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf8")


def timed(key, fn, *args):
    start = perf_counter()
    value = fn(*args)
    TIMES[key].append((perf_counter()-start)*1000)
    return value


def integrity():
    manifest = json.loads((ROOT/"baseline/history.json").read_text(encoding="utf-8-sig"))
    actual = {str(p): sha256(p.read_bytes()).hexdigest().upper()
              for p in Path("outputs").rglob("*") if p.is_file() and ROOT not in p.parents}
    assert manifest == actual
    return len(manifest)


def scenarios():
    raw = Path("scripts/cases9.txt").read_text(encoding="utf8")
    save("datasets/frozen.json", dict(data=raw, sha256=sha256(raw.encode()).hexdigest()))
    for line in raw.splitlines()[1:]:
        split, role, job, resume, weeks, hours, required, preferred, manual = line.split("|")
        if job == "@support":
            job = next(old.jobs("development"))[1]
            resume = old.RAW.replace("- Developed Python-based event-driven client-server services.",
                                     "- Developed event-driven client-server services.").replace(
                                         "Wrote SQL queries to validate records.", "Experience with SQL.")
            resume += "\nTraining\nPractical Python and SQL training.\nSkills\nGit\nPython"
        else:
            job = job.replace(";", "\n")
            resume = "Projects\nLab\n- "+resume[1:] if resume.startswith(">") else "Skills\n"+resume
        prefs = Preferences(role=role, weeks=int(weeks), hours=int(hours))
        gold = {norm(t): p for p, labels in (("REQUIRED", required), ("PREFERRED", preferred))
                for t in labels.split(",") if t}
        yield split, job, resume, prefs, gold, manual


# Manual catalog key crosswalk for the frozen labels. Added after the initial
# planner run, independent of lookup logic. Measures direct indexing only.
KEYS = [
    "sql model logs cli py ticket sheet office jira java hub kafka cass",
    "docker kube git graf", "sql sheet", "sql py kafka", "fast docker",
    "docker java", "py ml rag", "logs linux bash", "bash sql", "ticket logs jira",
]


def evaluate():
    db = timed("catalog", catalog)
    timed("graph", Catalog, list(db.nodes.values()))
    save("knowledge_base/catalog.json", [r.model_dump() for r in db.nodes.values()])
    save("prerequisites/order.json", dict(order=db.order, policy=POLICY, graph=GRAPH, knowledge=KB))
    stats = defaultdict(Counter)
    for i, (split, job, resume, prefs, gold, manual) in enumerate(scenarios()):
        c = stats[split]
        result = old.analyze_texts(resume, job, config=old.CONFIG)
        timed("classify", objectives, result, prefs)
        plan = timed("generate", generate, result, 0, prefs, "synthetic")
        assert plan == timed("regenerate", generate, result, 0, prefs, "synthetic")
        save(f"roadmaps/{i}.json", plan.model_dump())
        guesses = {norm(g.skill):g.priority for g in plan.goals if g.kind != "ADMINISTRATIVE_REVIEW"}
        correct = {k for k in guesses if guesses[k] == gold.get(k)}
        c.update(cases=1, expected=len(gold), returned=len(guesses), correct=len(correct),
                 preferred=sum(v == "PREFERRED" for v in gold.values()),
                 preferred_correct=sum(gold[k]=="PREFERRED" for k in correct))
        resource_gold = set(KEYS[i].split())
        selected = {r.id for k in guesses if (r := timed("lookup", db.lookup, k))}
        c.update(expected_resources=len(resource_gold), retrieved=len(selected), relevant=len(resource_gold & selected))
        refs = {f"E{n+1}" for n in range(len(result.evidence))}
        reqs = {r.requirement.id for r in result.results}
        priorities = [g.priority for g in plan.goals]
        assert not ("PREFERRED" in priorities and "REQUIRED" in priorities and
                    priorities.index("PREFERRED") < len(priorities)-1-priorities[::-1].index("REQUIRED"))
        assert all(set(g.evidence) <= refs and set(g.requirements) <= reqs for g in plan.goals)
        assert all(g.disposition=="review" for g in plan.goals if g.kind=="ADMINISTRATIVE_REVIEW")
        for group in result.alignment.contributions:
            targeted = [g for g in plan.goals if group.requirement_ids[0] in g.requirements]
            if group.relationship == "ANY_OF":
                assert len(targeted) == (0 if group.lower==1 else 1)
                c["alternatives"] += 1
            if group.relationship == "ALL_OF":
                assert {g.skill for g in targeted} == {m.text for m in group.members if m.lower != 1}
                c["compounds"] += 1
        for g in plan.goals:
            if g.kind in ("ADMINISTRATIVE_REVIEW", "DOCUMENTATION_GAP"):
                assert g.disposition == "review"
                assert not any(set(g.requirements) & set(t.requirements) and t.milestone == g.lesson
                               for t in plan.tasks)
        assert plan.revision == 0
        order = list(plan.assumed)
        for node in plan.resources:
            assert set(node.requires) <= set(order)
            slots = [j for j,t in enumerate(plan.tasks) if t.milestone == node.id]
            assert slots and sum(plan.tasks[j].hours for j in slots) == node.hours
            assert all(j < min(slots) for j,t in enumerate(plan.tasks) if t.milestone in node.requires)
            c["edges"] += len(node.requires)
            assert node.id=="portfolio" or node == db.nodes[node.id]
            order.append(node.id)
        assert len({(t.session,t.milestone) for t in plan.tasks}) == len(plan.tasks)
        assert all(1 <= t.week <= prefs.weeks for t in plan.tasks)
        assert all(sum(t.hours for t in plan.tasks if t.week == w) <= prefs.hours for w in range(1,prefs.weeks+1))
        c.update(tasks=len(plan.tasks), resources=len(plan.resources), weeks=prefs.weeks,
                 evidence_refs=sum(len(g.evidence) for g in plan.goals),
                 admin=sum(g.kind=="ADMINISTRATIVE_REVIEW" for g in plan.goals),
                 documentation=sum(g.kind=="DOCUMENTATION_GAP" for g in plan.goals))
        save(f"{split}/{i}.json", dict(role=prefs.role, expected=gold, actual=guesses,
             missing=sorted(gold.keys()-correct), extra=sorted(guesses.keys()-correct), manual=manual))
        if plan.tasks:
            plan.tasks[0].status = "COMPLETED"
            assert timed("progress", progress, plan).completed == 1
            c["progress"] += 1
    save("comparisons/counts.json", stats)
    save("reports/schedule.json", {
        "checks": ["priority order", "prerequisite order and hours", "week limits", "unique sessions",
                   "known resources", "active requirement and evidence IDs", "manual routing", "determinism"],
        "passed_cases": sum(c["cases"] for c in stats.values()),
        "scope": "Synthetic regression only. Manual label-to-key crosswalk measures direct lookup."})
    print(dict(stats))


def regress():
    old.ROOT = ROOT/"replay83"
    old.ROOT.mkdir(exist_ok=True)
    old.run("current")
    prior = json.loads(Path("outputs/phase83/current/metrics.json").read_bytes())
    current = json.loads((old.ROOT/"current/metrics.json").read_bytes())
    for k in ("development", "holdout", "retrieval"):
        assert current[k] == prior[k]
    parsing.ROOT = ROOT/"replay831"
    parsing.save("baseline/history", parsing.history())
    parsing.run("current")
    assert json.loads((parsing.ROOT/"reports/current.json").read_bytes()) == json.loads(
        Path("outputs/phase831/reports/current.json").read_bytes())
    return verify83.review()


if __name__ == "__main__":
    import torch
    torch.set_num_threads(3)
    assert os.getenv("HF_HUB_OFFLINE")=="1"
    with patch("http.client.HTTPSConnection", side_effect=AssertionError()) as guard:
        evaluate()
        checks = dict(revisions=regress(), external=guard.call_count, files=integrity())
        guard.assert_not_called()
    save("diagnostics/integrity.json", checks)
    save("performance/median-ms.json", {k:median(v) for k,v in TIMES.items()})
    print(checks)
