from unittest.mock import Mock
import json
import pytest
from scripts import live811 as live
from scripts.evaluate811 import cases, freeze, read
from src.provider import ExtractionError


def test_frozen():
    assert freeze_value()==live.PIN
    assert len(list(cases()))==21


def freeze_value():
    from scripts.evaluate811 import hashes, digest
    from pathlib import Path
    data=[dict(split=s,name=n,job=j,unknown=u,labels=[
        dict(g,source=t,start=j.index(t),end=j.index(t)+len(t)) for t,g in labels.items()])
        for s,n,j,labels,u in cases()]
    return digest([data,hashes([Path("scripts")/f for f in ("metrics74.py","grounding.py","evaluate811.py")])])


def test_reservation(tmp_path):
    path=tmp_path/"state.json"
    ledger=live.Ledger(path,1,{})
    ledger.reserve("case")
    resumed=live.Ledger(path,1,{})
    assert resumed.data["pending"]=="case"
    with pytest.raises(ExtractionError):
        resumed.reserve("case")
    with pytest.raises(ValueError):
        live.Ledger(path,1,{"model":"different"})


def test_controlled_resume(monkeypatch,tmp_path):
    monkeypatch.setattr(live,"OUT",tmp_path)
    monkeypatch.setattr(live,"ROOT",tmp_path/"live")
    monkeypatch.setattr(live,"freeze",lambda:live.PIN)
    monkeypatch.setenv("GROQ_MODEL",live.MODEL)
    monkeypatch.setenv("GROQ_API_KEY","synthetic-secret-marker")
    live.save(tmp_path/"current/identity.json",dict(dataset=live.PIN,**live.identity()))
    connection=Mock()
    response=connection.return_value.getresponse.return_value
    response.status=200
    response.getheader.return_value=None
    row=dict(line=5,skills=["MosaicLens"],relationship="SINGLE",category="TOOL_OR_PLATFORM",
             priority="REQUIRED",duration=None,proficiency=None)
    response.read.return_value=json.dumps(dict(usage={"total_tokens":25},choices=[
        dict(finish_reason="stop",message=dict(content=json.dumps({"requirements":[row]})))] )).encode()
    monkeypatch.setattr("src.provider.http.client.HTTPSConnection",connection)
    for _ in range(2):
        live.execute("hybrid",True,1)
    connection.assert_called_once()
    report=read(tmp_path/"live/hybrid/02.json")
    assert report["sent"][0]["lines"]=={"5":"Experience with MosaicLens"}
    assert report["delta"]["tp"]==1 and report["delta"]["lost"]==[]
    assert report["counts"]["tokens"]==25
    assert not any("synthetic-secret-marker" in p.read_text() for p in tmp_path.rglob("*.json"))
