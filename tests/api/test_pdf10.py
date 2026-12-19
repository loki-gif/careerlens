from io import BytesIO
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from backend.app.main import create_app
from src.evaluate_documents import ZeroEncoder


@pytest.fixture
def case():
    clock = [0]
    with patch("http.client.HTTPSConnection", side_effect=AssertionError()) as guard, TestClient(
        create_app(model=ZeroEncoder(), clock=lambda: clock[0]), base_url="http://127.0.0.1"
    ) as c:
        a = c.post("/api/v1/analyses", files={"resume": ("lab.txt", "Projects\nAtlas\n- Built Python services for café records.")},
                   data={"job_text": "Required:\nPython\nExcellent knowledge of SQL", "extraction_mode":"local"}).json()
        key = a["analysis_id"]
        yield c, "/api/v1/analyses/"+key, dict(analysis_id=key, revision=0), clock
    guard.assert_not_called()


def read(response):
    assert response.status_code == 200, response.text[:200]
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["cache-control"] == "no-store"
    return " ".join(" ".join(p.extract_text().split()) for p in PdfReader(BytesIO(response.content)).pages)


def test_alignment(case):
    c, url, body, _ = case
    deadline = c.app.state.store.get(body["analysis_id"]).deadline
    path = url+"/reports/alignment"
    res = c.post(path, json=body)
    text = read(res)
    assert "CareerLens-alignment.pdf" in res.headers["content-disposition"]
    assert "café" not in text and "Excellent knowledge of SQL" not in text
    assert "Unverified" in text and "No recommendations generated" in text
    detail = read(c.post(path, json=dict(body, evidence=True, sources=True)))
    assert "café" in detail and "Atlas" in detail and "Excellent knowledge of SQL" in detail
    assert body["analysis_id"] not in detail
    assert c.app.state.store.get(body["analysis_id"]).deadline == deadline


@pytest.mark.parametrize("override,code", [({"analysis_id":"other"},409), ({"revision":1},409),
                                          ({"notes":True},422), ({"sources":1},422), ({"path":"x"},422)])
def test_invalid(case, override, code):
    c, url, body, _ = case
    assert c.post(url+"/reports/alignment", json={**body,**override}).status_code == code


def test_roadmap(case):
    c, url, body, _ = case
    path = url+"/reports/roadmap"
    spec = dict(body,plan_id=None,version=0)
    assert c.post(path,json=spec).status_code==409
    view = c.post(url+"/roadmap",json=dict(spec,preferences={})).json()
    spec.update(plan_id=view["plan_id"])
    assert "Weekly schedule" in read(c.post(path,json=spec))
    edit = dict(status="COMPLETED",studied=2,note="private annotation")
    assert c.patch(url+"/roadmap/tasks/T1",json=dict(spec,change=edit)).status_code==200
    assert c.post(path,json=spec).status_code==409
    spec.update(version=1)
    assert "private annotation" not in read(c.post(path,json=spec))
    assert "private annotation" in read(c.post(path,json=dict(spec,notes=True)))
    assert "Deliverable" not in read(c.post(path,json=dict(spec,exercises=False)))
    draft = dict(analysis_id=body["analysis_id"],expected_revision=0,changes=[dict(action="confirm",target="R1")])
    assert c.post(url+"/requirements/revise",json=draft).status_code==200
    assert c.post(path,json=dict(spec,revision=1)).status_code==409
    assert c.post(url+"/reports/alignment",json=body).status_code==409
    assert "Revision 1" in read(c.post(url+"/reports/alignment",json=dict(body,revision=1)))


def test_lifecycle_and_failure(case):
    c,url,body,clock=case
    path=url+"/reports/alignment"
    assert c.post(path,content="x"*17000).status_code==413
    with patch("backend.app.reports.Document.finish",side_effect=RuntimeError("secret")):
        r=c.post(path,json=body)
        assert r.status_code==500 and "secret" not in r.text
    with patch("backend.app.reports.Document.finish",side_effect=lambda:clock.append(clock.pop()+99999)):
        assert c.post(path,json=body).status_code==404


def test_deleted(case):
    c,url,body,_=case
    c.delete(url)
    assert c.post(url+"/reports/alignment",json=body).status_code==404


def test_stale_advice(case):
    c,url,body,_=case
    assert c.post(url+"/recommendations",json={}).status_code==200
    entry=c.app.state.store.get(body["analysis_id"])
    entry.view.recommendations.revision=1
    assert c.post(url+"/reports/alignment",json=dict(body,advice=True)).status_code==409

def test_contact_redaction_and_literal_input():
    from backend.app.pdf_layout import clean
    text = clean("C++ <sample> token=fictionalvalue name@example.invalid +1 555 010 1234")
    assert text.startswith("C++ <sample>") and text.count("[redacted]")==3


def test_concurrent_report_rejected(case):
    c,url,body,_=case
    store=c.app.state.store
    entry=store.get(body["analysis_id"])
    with patch("backend.app.reports.Document.finish",side_effect=lambda:store.update(entry,None)):
        assert c.post(url+"/reports/alignment",json=body).status_code==409
