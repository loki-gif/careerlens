import json
from unittest.mock import Mock

import pytest

from scripts import recover811 as rec
from scripts.live811 import Ledger, run_case


@pytest.mark.parametrize("mode,index", [("dynamic",2),("hybrid",3)])
@pytest.mark.parametrize("code", ["json_validate_failed","invalid_json_schema"])
def test_schema_failure(monkeypatch,tmp_path,mode,index,code):
    monkeypatch.setenv("GROQ_API_KEY","fixture")
    monkeypatch.setenv("GROQ_MODEL",rec.MODEL)
    connection=Mock()
    response=connection.return_value.getresponse.return_value
    response.status=400
    response.getheader.return_value=None
    response.read.return_value=json.dumps({"error":{"code":code,"message":"discard-marker"}}).encode()
    monkeypatch.setattr("src.provider.http.client.HTTPSConnection",connection)
    ledger=Ledger(tmp_path/"ledger.json",4,{})
    ledger.data["used"]=3
    report=run_case(list(rec.cases())[index],mode,ledger,"case")
    assert rec.reviewed_failure(report)
    assert report["extraction"]["diagnostics"][0]["schema_error"]==code
    assert "discard-marker" not in json.dumps(report)
    assert ledger.data["used"]==4
    connection.assert_called_once()
    if mode=="hybrid":
        assert report["rows"]==report["local"]["rows"] and rec.status(report)=="partial"
    else:
        assert not report["rows"] and rec.status(report)=="failed"
    pair=rec.compare_cases({mode:{index:report}})
    assert pair["complete"] is None
    assert pair["failure_aware"]["scores"][mode]["counts"]["expected"]>0


def test_failed_smoke_does_not_loop_or_block_reviewed_resume(tmp_path,monkeypatch):
    monkeypatch.setattr(rec,"ROOT",tmp_path/"previous")
    monkeypatch.setattr(rec,"NEXT",tmp_path/"next")
    ledger=Ledger(rec.NEXT/"ledger.json",32,{})
    ledger.data["used"]=3
    failed=dict(counts=dict(invalid_spans=0,failed=1),proposals=[],
                extraction=dict(requested_mode="dynamic",diagnostics=[
                    dict(http=400,code="PROVIDER_SCHEMA_REJECTED")]))
    rec.save(rec.ROOT/"dynamic/02.json",failed)
    def attempt(case,mode,budget,key):
        budget.data["last"]=0
        budget.reserve(key)
        return failed
    runner=Mock(side_effect=attempt)
    monkeypatch.setattr(rec,"run_case",runner)
    rec.resume("dynamic",ledger,4,True)
    rec.resume("dynamic",ledger,4,True)
    rec.resume("dynamic",ledger,4,False)
    runner.assert_called_once()
    assert ledger.data["used"]==4 and ledger.data["pending"] is None
    rec.resume("dynamic",ledger,5,False)
    assert runner.call_args.args[-1]=="dynamic/00.json"
    assert rec.read(rec.ROOT/"dynamic/02.json")==failed
    assert ledger.data["used"]==5
