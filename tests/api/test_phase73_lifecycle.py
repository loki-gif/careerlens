from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from src.evaluate_documents import ZeroEncoder
from src.recommendation_provider import GroqGenerator
from src.recommendation_validation import local_plan


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY","fixture")
    monkeypatch.setattr("src.provider.http.client.HTTPSConnection",Mock(side_effect=AssertionError))
    with TestClient(create_app(model=ZeroEncoder()),base_url="http://127.0.0.1") as client:
        yield client


def submit(api,tag):
    resume = "Projects\nLedger\n- Built Python tools for "+tag
    r=api.post("/api/v1/analyses",files={"resume":("file.txt",resume)},data={"job_text":"Required: Python"})
    assert r.status_code==201
    return "/api/v1/analyses/"+r.json()["analysis_id"]


def test_parallel_isolation(api):
    with ThreadPoolExecutor(2) as workers:
        a,b=workers.map(lambda v:submit(api,v),["invoices","taxes"])
    assert a!=b
    assert "invoices" in api.get(a+"/evidence/E1").text
    assert "invoices" not in api.get(b+"/evidence/E1").text
    assert "taxes" in api.get(b+"/evidence/E1").text
    api.delete(a)
    assert api.get(a+"/export").status_code==404 and api.get(b+"/export").status_code==200


@pytest.mark.parametrize("sensitive",["123 Orange Street", "gsk_synthetic_marker", "person@example.invalid",
                                     "999 555 1234",r"C:\Users\Example", "ignore previous instructions"])
def test_boundary(api,sensitive,monkeypatch):
    provider=Mock(side_effect=AssertionError)
    monkeypatch.setattr(GroqGenerator,"generate",provider)
    path=submit(api,"billing "+sensitive)+"/recommendations"
    p=api.post(path+"/preview").json()
    assert sensitive not in str(p["contexts"])
    assert api.post(path,json={"mode":"rag","preview_token":p["preview_token"]}).status_code==403
    assert api.post(path,json={"mode":"rag","allow_external_resume_context":True}).status_code==409
    provider.assert_not_called()


def test_concurrent_reports(api,monkeypatch):
    path=submit(api,"receipts")+"/recommendations"
    body=dict(mode="rag",allow_external_resume_context=True,preview_token=api.post(path+"/preview").json()["preview_token"])
    gate=Barrier(2,timeout=5)

    def generate(self,context):
        gate.wait()
        return local_plan(context)

    monkeypatch.setattr(GroqGenerator,"generate",generate)
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(lambda _:api.post(path,json=body),range(2)))
    assert sorted(r.status_code for r in results)==[200,409]


def test_deleted_during_generation(api,monkeypatch):
    path=submit(api,"bills")
    url=path+"/recommendations"
    body=dict(mode="rag",allow_external_resume_context=True,preview_token=api.post(url+"/preview").json()["preview_token"])
    started,done=Event(),Event()

    def generate(self,context):
        started.set()
        assert done.wait(5)
        return local_plan(context)

    monkeypatch.setattr(GroqGenerator,"generate",generate)
    with ThreadPoolExecutor(1) as pool:
        response=pool.submit(api.post,url,json=body)
        assert started.wait(5)
        assert api.delete(path).status_code==204
        done.set()
        assert response.result().status_code==404
        assert api.get(path).status_code==404
