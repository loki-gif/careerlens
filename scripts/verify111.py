"""Verify stored offline acceptance records and check the frozen historical manifest."""
import json
from pathlib import Path

from pypdf import PdfReader

from backend.app.main import app
from .audit111 import ROOT, integrity, save


def read(path):
    return json.loads((ROOT/path).read_bytes())


def verify():
    integrity()
    assert app.openapi() == json.loads(Path("docs/openapi.json").read_bytes())
    steps = set()
    scans = 0
    for stage in ("security", "expiry", "after"):
        result = read(f"browser/reports/{stage}-browser.json")["msedge"]
        assert result["status"] == "passed" and not any(result["axe"].values())
        assert not (ROOT/f"browser/{stage}-calls.log").read_bytes()
        steps.update(int(s.split()[0]) for s in result["steps"])
        scans += len(result["axe"])
    assert steps == set(range(1,22)) and scans == 20
    for kind in ("alignment", "roadmap"):
        assert len(PdfReader(ROOT/f"browser/reports/browser-{kind}.pdf").pages)
    checks = read("regression/checks.json")
    assert checks["revisions"] == 7 and len(checks["pdf"]) == 12
    pages = sum(row["pages"] for row in checks["pdf"].values())
    assert read("regression/reports/schedule.json")["passed_cases"] == 10
    for mode in ("benchmark","replay"):
        assert read(f"privacy/{mode}.json")["https_attempts"] == 0
    bench = read("performance/bench.json")
    assert bench["model_loads"] == 1 and bench["concurrency"]["failed"] == 0
    summary = dict(historical=len(read("baseline/history.json")), browser=len(steps), axe=scans,
                   scenarios_with_provider_calls=0, pdf_pages=pages, schema="matched")
    save("diagnostics/verification", summary)
    print(summary)


if __name__ == "__main__":
    verify()
