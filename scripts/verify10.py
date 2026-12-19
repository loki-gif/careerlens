"""Read-only checks on the local Phase 10 evaluation and frozen history."""
import hashlib
import json
from pathlib import Path

from pypdf import PdfReader

from backend.app.main import create_app

ROOT = Path("outputs/phase10")


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def main():
    frozen = {Path(k.replace("\\", "/")): v for k, v in read("baseline/history.json").items()}
    current = {p: hashlib.sha256(p.read_bytes()).hexdigest().upper()
               for p in Path("outputs").rglob("*") if p.is_file() and ROOT not in p.parents}
    assert frozen == current and len(current) == 1206, "Historical output drift"
    assert create_app().openapi() == json.loads(Path("docs/openapi.json").read_bytes())
    assert not (ROOT / "reports/calls.log").read_bytes().strip()
    summary = {"unchanged": len(current), "schema": "matched"}
    scenarios = set()
    for stage, count in (("before", 45), ("after", 50), ("expiry", 0)):
        record = read(f"reports/{stage}-browser.json")["msedge"]
        assert record["status"] == "passed"
        shots = list((ROOT / "screenshots" / stage).glob("*.png"))
        assert len(shots) == count, (stage, len(shots))
        violations = sum(map(len, record["axe"].values()))
        summary[stage] = dict(shots=len(shots), scans=len(record["axe"]), violations=violations)
        if stage != "before":
            scenarios.update(int(s.split()[0]) for s in record["steps"])
    assert scenarios == set(range(1, 16))
    summary["scenarios"] = len(scenarios)
    for kind, title in (("alignment", "Resume and Job Alignment"), ("roadmap", "Personalized Learning Roadmap")):
        reader = PdfReader(ROOT / f"reports/browser-{kind}.pdf")
        assert title in reader.pages[0].extract_text()
        summary[kind] = len(reader.pages)
    stats = read("evaluation/pdf.json")
    assert len(stats) == 12
    summary["evaluation_pages"] = sum(r["pages"] for r in stats.values())
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
