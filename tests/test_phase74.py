"""Offline safety, coordinate, identity, recovery and replay regressions."""
from dataclasses import asdict
import json
from unittest.mock import Mock

import pytest

from scripts.evaluate74 import identities, replay, INVALID
from scripts.grounding import audit, form_text, span_ok
from scripts.metrics74 import pair
from scripts.phase73_cases import cases, Scripted
from src.analysis_service import analyze_texts
from src.config import AnalysisConfig
from src.dynamic_requirement_extraction import identity
from src.evaluate_documents import ZeroEncoder
from src.extraction import extract_job
from src.extraction_plan import Budget
from src.provider import ExtractionError, Groq
from src.text_cleaning import clean_text


def row(n, *terms, rel="SINGLE", cat="TOOL_OR_PLATFORM"):
    return dict(line=n,skills=list(terms),relationship=rel,category=cat,
                priority="UNSPECIFIED",duration=None,proficiency=None)


def fake(*attempts):
    p = Mock(model="synthetic")
    p.name = "scripted"
    p.extract.side_effect = [dict(requirements=list(rows)) for rows in attempts]
    return p


def extract(text, *rows):
    return extract_job(text,"dynamic",fake(rows),budget=Budget(corrections=0))


def test_short_coordinates():
    _,_,(job,labels)=next(cases())
    wire=form_text(job)
    rows,meta=extract_job(wire,"dynamic",Scripted(labels))
    assert len(rows)==8 and all(audit(wire,asdict(r))["supported"] for r in rows)
    assert not any(audit(job,asdict(r))["valid_span"] for r in rows)
    assert meta.requests==1 and meta.planned_processed


def test_coordinate_system():
    original="  Café  team\r\n\r\n\tZetaDB"
    rows,_=extract(original,row(3,"ZetaDB"))
    source=asdict(rows[0].sources[0])
    assert span_ok(original,source)
    assert not span_ok(clean_text(original),source)
    assert not span_ok(original,dict(source,start=0,end=6))
    assert not span_ok(original,dict(source,end=999))
    assert not span_ok(original,dict(source,start=-6))
    assert not span_ok("Cafe\u0301",dict(text="Café",start=0,end=4))


def test_span_is_not_support_or_gold():
    items,meta=extract("Python",row(1,"Python"))
    pred=asdict(items[0])
    labels={"Python":row(1,"Rust")}
    result=pair("Python",labels,[pred],asdict(meta))
    assert result["counts"]["strict"]==0 and result["counts"]["supported"]==1
    assert audit("Python",dict(pred,skills=["Rust"]))==dict(valid_span=True,supported=False)


@pytest.mark.parametrize("source,term", [
    ("Use OrbitDB to replicate state.","orbitdb"),("Docker experience","docker"),
    ("Basic gRPC knowledge","grpc"),("Clear communication during incidents","communication"),
    ("Applying IAM policies","iam"),("Kafka-compatible Redpanda","kafka-compatible redpanda")])
def test_identity(source,term):
    assert identity(source)==term


def test_distinct():
    words=["Java","JavaScript","SQL","NoSQL","React","React Native","AWS","AWS certification"]
    assert len(set(map(identity,words)))==len(words)


@pytest.mark.parametrize("text,terms,rel",[
    ("A or B",["A","B"],"SINGLE"),("A and B",["A and B"],"ALL_OF")])
def test_repair(text,terms,rel):
    items,_=extract(text,row(1,*terms,rel=rel))
    assert items[0].skills==("a","b") and items[0].relationship==("ANY_OF" if "or" in text else "ALL_OF")


@pytest.mark.parametrize("text,terms,rel",[
    ("Kafka-compatible Redpanda",["Kafka"],"SINGLE"),
    ("A, B or C",["A","C"],"ANY_OF"),
    ("A or B",["A"],"ANY_OF"),("A and B",["A"],"ALL_OF"),("A and B",["A","A"],"ALL_OF"),
    ("A or B or C",["A","C"],"ANY_OF"),("A and B or C",["A","C"],"ANY_OF"),
    ("Cloud tools such as X and Y",["X","Y"],"ALL_OF"),
    ("Use AWS services, e.g. ECS and Fargate",["ECS"],"SINGLE"),
    ("Monitor GCP applications, including GKE and Cloud Run",["GKE","Cloud Run"],"ALL_OF")])
def test_refuse_ambiguous(text,terms,rel):
    with pytest.raises(ExtractionError):
        extract(text,row(1,*terms,rel=rel))


def test_task_context():
    text="Configure Kubernetes deployments.\nTroubleshoot Kubernetes networking."
    items,_=extract(text,row(1,"Kubernetes"),row(2,"Kubernetes"))
    assert [r.source_text for r in items]==text.splitlines()


def test_duplicate_contribution():
    sentence="Use ArgoCD to reconcile deployments after a rollback."
    p=fake([row(1,"Use ArgoCD"),row(2,sentence,cat="TECHNICAL_SKILL")])
    result=analyze_texts("Projects\nLab\n- Configured ArgoCD releases.",sentence+"\n"+sentence,
                         config=AnalysisConfig(extraction_mode="dynamic",matching_mode="hybrid",scoring=True),
                         provider=p,model=ZeroEncoder())
    meta=result.metadata.extraction
    assert meta.duplicates==meta.category_conflicts==1
    assert len(result.results)==len(result.alignment.contributions)==1
    r=result.results[0].requirement
    assert len(r.sources)==2 and r.skills==("argocd",)


def test_selective():
    p=fake([row(2,"A"),row(3,"B",rel="ANY_OF")],
           [row(3,"B","C",rel="ANY_OF")],[row(4,"D")])
    rows,meta=extract_job("Required:\nA\nB or C\nUse D\nBenefits\nFree snacks","dynamic",p)
    assert len(rows)==3 and all(r.priority=="REQUIRED" for r in rows)
    assert [call.args[0] for call in p.extract.call_args_list[1:]]==[{3:"B or C"},{4:"Use D"}]
    assert meta.initial_accepted==1 and meta.initial_uncovered==meta.recovered_lines==[3,4]
    assert meta.recovered==2 and meta.remaining_rejected==meta.retries==meta.corrective==0
    assert meta.requests==3 and meta.semantic_requests==meta.omission_requests==1


@pytest.mark.parametrize("limit",[0,1])
def test_failed_correction(limit):
    p=fake([row(1,"A"),row(2,"B",rel="ANY_OF")],[])
    rows,m=extract_job("A\nB or C","dynamic",p,budget=Budget(corrections=limit))
    assert len(rows)==1 and m.status=="PARTIAL_EXTRACTION"
    assert m.requests==1+limit and m.remaining_rejected==1 and m.uncovered_lines==[2]


def test_replay(tmp_path,monkeypatch):
    monkeypatch.setattr(Groq,"_complete",lambda *a:pytest.fail("network"))
    ids=identities()
    live=tmp_path/"live"
    live.mkdir()
    _,_,(job,labels)=next(cases())
    rows,meta=extract_job(form_text(job),"dynamic",Scripted(labels))
    payload=dict(identity=ids["short"],extraction=dict(asdict(meta),provider="groq",model=ids["short"]["model"]),
                 requirements=list(map(asdict,rows)))
    path=live/"short.json"
    path.write_text(json.dumps(payload))
    assert replay(tmp_path,tmp_path/"old")["current"]["short"]["status"]=="COMPLETED"
    (live/"resume.json").write_text(json.dumps(dict(identity=ids["resume"],mode="rag",fallback=False,
        model=ids["resume"]["model"],accepted=0,abstained=1,review=[],requests=1,usage={})))
    states=replay(tmp_path,tmp_path/"old")["current"]
    assert states["short"]["status"]==states["rag"]["status"]=="COMPLETED"
    path.write_text(json.dumps(dict(payload,identity={})))
    assert replay(tmp_path,tmp_path/"old")["current"]["short"]["status"]==INVALID
