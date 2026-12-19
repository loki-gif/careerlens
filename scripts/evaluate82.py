"""Synthetic HTTP revision replay against independently assembled clean matcher inputs."""
import hashlib
import json
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import main, recalculation
from src import analysis_service, scoring
from src.hybrid_matching import hybrid_match
from src.schemas import JobRequirement, Priority

ROOT = Path("outputs/phase82")
RESUME = "Projects\nBilling lab\n- Built Python services for invoices."
JOB = "Required:\nPython\nSQL\nExperience with NimbusForge"
YES, NO = "SUPPORTED", "NO_EVIDENCE_RETRIEVED"
GAP = "REQUIRED_EVIDENCE_GAP"
# Active member groups, expected decisions, alignment and gap labels in each corrected scope.
CASES = {
    "confirm": (["Python","SQL"], [YES,NO], .5, [GAP]),
    "exclude": (["Python"], [YES], 1., []),
    "empty": ([], [], None, []),
    "grounded": (["Python","SQL","NimbusForge"], [YES,NO,NO], 1/3, [GAP,GAP]),
    "custom": (["Python","SQL","SlateOrbit"], [YES,NO,NO], 1/3, [GAP,GAP]),
    "either": (["Python|SQL"], [YES], 1., ["ALTERNATIVE_SATISFIED"]),
    "both": (["Python&SQL"], ["PARTIALLY_SUPPORTED"], .5, ["PARTIAL_REQUIREMENT",GAP]),
}


def save(path, data):
    target = ROOT/path
    target.parent.mkdir(exist_ok=True, parents=True)
    raw = json.dumps(data, sort_keys=True, indent=2).encode()
    target.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def integrity():
    snapshot = json.loads((ROOT/"baseline/identity.json").read_text())
    files = snapshot["files"]
    changed = [k for k,v in files.items() if not Path(k).is_file()
               or hashlib.sha256(Path(k).read_bytes()).hexdigest()!=v]
    save("diagnostics/history.json",dict(checked=len(files), changed=changed))
    assert not changed, "Historical file changes detected"
    return len(files)


def plan(name, original, source):
    first, second = original
    exclude = dict(action="exclude",target=second.id)
    if name=="confirm":
        return [dict(action="confirm",target=first.id)], original
    if name=="exclude":
        return [exclude], [first]
    if name=="empty":
        return [exclude,dict(action="exclude",target=first.id)], []
    limitation = "User interpretation. Verify qualifications independently."
    if name in ("either","both"):
        relation = "ANY_OF" if name=="either" else "ALL_OF"
        label = "Python or SQL" if name=="either" else "Python and SQL"
        value = dict(text=label, category="TECHNICAL_SKILL", priority="REQUIRED",
                     skills=["Python","SQL"], relationship=relation)
        expected = replace(first, text=label, category="TECHNICAL_SKILL", method="user_edited",
                           skills=("Python","SQL"), relationship=relation, limitation=limitation)
        return [dict(action="edit",target=first.id,value=value),exclude], [expected]
    linked = name=="grounded"
    term = "NimbusForge" if linked else "SlateOrbit"
    expected = JobRequirement("U1_1",term,Priority.REQUIRED,source.text if linked else None,
                              "TECHNICAL_SKILL",skills=(term,),method="user_added",
                              sources=(source,) if linked else (),limitation=limitation)
    op = dict(action="add",value=dict(text=term,category="TECHNICAL_SKILL",priority="REQUIRED",
                                     skills=[term],relationship="SINGLE"))
    if linked:
        op["source"] = dict(start=source.start,end=source.end,text=source.text)
    return [op], [*original,expected]


def run(c, name, transport):
    ms = dict(match=0.,score_including_gaps=0.,gaps=0.,downstream=0.)

    def timed(key, fn):
        def call(*args,**kw):
            start = perf_counter()
            result = fn(*args,**kw)
            ms[key] = ms.get(key,0.) + (perf_counter()-start)*1000
            return result
        return call

    response = timed("initial", c.post)("/api/v1/analyses",
        files={"resume":("synthetic.txt",RESUME)}, data=dict(job_text=JOB,extraction_mode="local"))
    assert response.status_code==201
    a = response.json()
    key = a["analysis_id"]
    store = c.app.state.store
    initial = store.get(key)
    original = [g.requirement for g in initial.result.results]
    assert [r.text for r in original]==["Python","SQL"]
    path = "/api/v1/analyses/"+key
    rec = path+"/recommendations"
    token = c.post(rec+"/preview").json()["preview_token"]
    assert c.post(rec,json=dict(mode="rule-based")).status_code==200
    ops, expected = plan(name, original, initial.view.review.sources[-1])
    body = dict(analysis_id=key, expected_revision=0, changes=ops)
    endpoint = path+"/requirements/"
    with ExitStack() as stack:
        for module,attr,metric in [(recalculation,"hybrid_match","match"),
                (recalculation,"score_analysis","score_including_gaps"),
                (recalculation,"calculate","downstream")]:
            stack.enter_context(patch.object(module,attr,timed(metric,getattr(module,attr))))
        gaps = scoring.gaps_for
        stack.enter_context(patch.object(scoring,"gaps_for",timed("gaps",lambda *args:list(gaps(*args)))))
        parse = stack.enter_context(patch.object(analysis_service,"extract_structured_evidence"))
        extract = stack.enter_context(patch.object(analysis_service,"extract_job"))
        validation = timed("validate",c.post)(endpoint+"validate",json=body)
        assert validation.status_code==200 and store.get(key).view.review.revision==0
        response = timed("apply",c.post)(endpoint+"revise",json=body)
        assert response.status_code==200
        assert parse.call_count==extract.call_count==0
    entry = store.get(key)
    b = response.json()
    clean = replace(initial.result, results=hybrid_match(expected,initial.result.evidence,
                    initial.result.metadata.config),alignment=None)
    clean.alignment = scoring.score_analysis(clean)
    labels, decisions, score, gap_labels = CASES[name]
    active = [g.requirement for g in entry.result.results]
    actual = b["alignment"]
    rejected = c.post(rec,json=dict(mode="rag",allow_external_resume_context=True,preview_token=token))
    with patch.object(recalculation,"calculate",side_effect=RuntimeError()):
        failure = c.post(endpoint+"revise",json=dict(body,expected_revision=1,
            changes=[dict(action="add",value=dict(text="Rollback",priority="REQUIRED",
                         category="TECHNICAL_SKILL",relationship="SINGLE",skills=["Rollback"]))]))
    checks = dict(revision=b["review"]["revision"]==1 and validation.json()["items"]==b["review"]["items"],
        active=active==expected and [(" & " if r.relationship=="ALL_OF" else " | ").join(r.skills).replace(" ","")
                                    for r in active]==labels,
        decisions=[g.outcome for g in entry.result.results]==decisions,
        expected_score=actual["assessable_alignment"]==score,
        expected_gaps=sorted(g["category"] for g in actual["gaps"])==sorted(gap_labels),
        matches=clean.results==entry.result.results, score=clean.alignment==entry.result.alignment,
        gaps=clean.alignment.gaps==entry.result.alignment.gaps,
        sources=all(0<=s.start<s.end<=len(JOB) and JOB[s.start:s.end]==s.text for r in active for s in r.sources),
        baseline=[i.original for i in entry.view.review.items if i.original]==original
                 and initial.view.model_dump(mode="json")==a and a["evidence"]==b["evidence"],
        invalidated=b["recommendations"] is None and rejected.status_code==409,
        rollback=failure.status_code==503 and store.get(key) is entry, offline=transport.call_count==0)
    save(f"revisions/{name}.json",dict(original=a["results"],changes=ops,expected=CASES[name],
         original_alignment=a["alignment"],actual=b["results"],alignment=actual,expect_invalidation=True))
    save(f"comparisons/{name}.json",checks)
    assert all(checks.values()), (name,[k for k,v in checks.items() if not v])
    assert c.delete(path).status_code==204
    return checks,ms


if __name__=="__main__":
    import os
    import torch
    assert os.getenv("HF_HUB_OFFLINE")=="1", "Use cached MiniLM only"
    torch.set_num_threads(3)
    digest = save("datasets/review.json",dict(resume=RESUME,job=JOB,cases=CASES))
    stats, times = {}, {}
    with patch("src.provider.http.client.HTTPSConnection",side_effect=AssertionError()) as transport, \
            TestClient(main.create_app(),base_url="http://127.0.0.1") as client:
        for case in CASES:
            stats[case],times[case] = run(client,case,transport)
    save("performance/revisions.json",times)
    report = dict(dataset=digest,historical=integrity(),cases=len(stats),external=transport.call_count,
                  repeat_parse=0,repeat_extraction=0,passed={k:sum(row[k] for row in stats.values())
                  for k in stats["confirm"]})
    save("reports/revisions.json",report)
    print(report)
