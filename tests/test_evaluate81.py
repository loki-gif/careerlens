import pytest

from scripts import evaluate81 as ev
from scripts import live81


def test_frozen_holdout():
    rows=list(ev.annotated("holdout"))
    assert len(rows)==20
    assert ev.frozen(rows)["digest"]=="8409ebf421f5ee0f0e53e6e3a2a4acd73002a8038640500cace0a9d19ba10e36"


def test_counts_failed_jobs(monkeypatch):
    def fail(*args):
        raise RuntimeError
    monkeypatch.setattr(ev,"extract_job",fail)
    row=ev.assess(next(ev.annotated("development")),"local")
    assert row["metrics"]["canonical"]["recall"]==0
    assert ev.summary([row])["conditional"] is None


def test_no_implicit_live(monkeypatch):
    monkeypatch.setenv("CAREERLENS_LIVE","0")
    monkeypatch.setattr("sys.argv",["live81","--permission","job"])
    with pytest.raises(SystemExit):
        live81.main()
