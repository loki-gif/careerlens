from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from src.evaluate_documents import ZeroEncoder


@pytest.fixture
def local():
    clock = [0]
    with patch("http.client.HTTPSConnection", side_effect=AssertionError()) as transport, TestClient(
        create_app(model=ZeroEncoder(), clock=lambda: clock[0]), base_url="http://127.0.0.1"
    ) as c:
        def upload():
            a = c.post("/api/v1/analyses", files={"resume": ("r.txt", "Skills\nSQL")},
                       data={"job_text": "Required: SQL", "extraction_mode": "local"}).json()
            return "/api/v1/analyses/" + a["analysis_id"]
        path = upload()
        yield c, path, clock, upload
        transport.assert_not_called()


def token(view):
    return {k: view[k] for k in ("analysis_id", "revision", "version", "plan_id")}


def test_progress(local):
    c, path, _, upload = local
    original = c.get(path).json()
    url = path+"/roadmap"
    initial = c.get(url).json()
    assert initial["plan"] is None
    body = dict(token(initial), preferences={})
    assert c.post(upload()+"/roadmap", json=body).status_code == 409
    current = c.post(url, json=body).json()
    assert c.post(url, json=body).status_code == 409
    task = url+"/tasks/T1"
    for status, count in [("IN_PROGRESS", 0), ("COMPLETED", 1), ("NOT_STARTED", 0), ("SKIPPED", 0), ("DEFERRED", 0)]:
        edit = dict(token(current), change=dict(status=status, studied=2, note="sample"))
        assert c.patch(task+"9", json=edit).status_code == 404
        current = c.patch(task, json=edit).json()
        assert current["progress"]["completed"] == count
        assert current["progress"]["percent"] == count*100
        assert current["progress"]["studied"] == 2
        assert c.patch(task, json=edit).status_code == 409
    assert c.get(url+"/export", params=token(current)).json() == current
    same = c.post(url, json=dict(token(current), preferences={"weeks":8})).json()
    assert same["plan"]["tasks"][0]["note"] == "sample"
    split = c.post(url, json=dict(token(same), preferences={"hours":1})).json()
    assert all(not t["note"] for t in split["plan"]["tasks"])
    assert c.get(path).json() == original
    assert c.patch(task, content="x"*16500).status_code == 413
    assert c.patch(task, json=dict(token(split), change=dict(status="BAD", studied=-1, note=""))).status_code == 422


@pytest.mark.parametrize("delete", [True, False])
def test_lifecycle(local, delete):
    c, path, clock, _ = local
    url = path+"/roadmap"
    body = dict(token(c.get(url).json()), preferences={})
    current = c.post(url, json=body).json()
    draft = dict(analysis_id=current["analysis_id"], expected_revision=0, changes=[dict(action="confirm", target="R1")])
    assert c.post(path+"/requirements/revise", json=draft).status_code == 200
    stale = c.get(url).json()
    assert stale["stale"] and stale["plan"] is None
    assert c.get(url+"/export", params=token(current)).status_code == 409
    assert c.patch(url+"/tasks/T1", json=dict(token(stale), change=dict(
        status="COMPLETED", studied=1, note=""))).status_code == 409
    assert c.post(url, json=dict(token(stale), preferences={})).json()["plan"]["revision"] == 1
    if delete:
        c.delete(path)
    else:
        clock[0] += 100000
    assert c.get(url).status_code == c.post(url, json=body).status_code == 404

def test_tighter_settings_and_failed_updates_are_atomic(local):
    c, path, _, _ = local
    url = path+"/roadmap"
    store = c.app.state.store
    limits = store.settings
    data = token(c.get(url).json())
    store.settings = limits.model_copy(update={"roadmap_hours": 3})
    assert c.post(url, json=dict(data, preferences={})).status_code == 422
    store.settings = limits.model_copy(update={"roadmap_bytes": 10})
    assert c.post(url, json=dict(data, preferences={})).status_code == 413
    assert c.get(url).json()["plan"] is None
    store.settings = limits.model_copy(update={"roadmap_note": 3})
    plan = c.post(url, json=dict(data, preferences={})).json()
    assert c.patch(url+"/tasks/T1", json=dict(token(plan), change=dict(
        status="COMPLETED", studied=0, note="too long"))).status_code == 422
    assert c.get(url).json() == plan
