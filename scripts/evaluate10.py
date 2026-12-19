"""Synthetic, network-disabled evaluation of local A4 downloads."""
import json
import os
from io import BytesIO
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from fastapi.testclient import TestClient
from pypdf import PdfReader
import pypdfium2 as pdfium

from backend.app.main import create_app
from .evaluate83 import jobs
from .evaluate831 import document

ROOT = Path("outputs/phase10")
BASE = "/api/v1/analyses"


def inspect(path):
    reader = PdfReader(BytesIO(path.read_bytes()))
    pages = pdfium.PdfDocument(str(path))
    assert len(pages) == len(reader.pages) > 0
    text = []
    for i, page in enumerate(reader.pages):
        assert abs(float(page.mediabox.width)-595.28) < 1 and abs(float(page.mediabox.height)-841.89)<1
        part = " ".join(page.extract_text().split())
        assert "CareerLens" in part and f"Page {i+1}" in part
        text.append(part)
        rendered = pages[i]
        chars = rendered.get_textpage()
        body = 0
        for j in range(chars.count_chars()):
            left, bottom, right, top = chars.get_charbox(j)
            if right <= left or top <= bottom:
                continue
            assert left>=38 and right<=560 and bottom>=20 and top<=830, (path,i,j,left,right,bottom,top)
            if 46<bottom<780:
                body += 1
                assert top < 780
        assert body, (path,i)
        if i in {0, 1, len(pages)-1}:
            rendered.render(scale=1.4).to_pil().save(ROOT/"design"/f"{path.stem}-{i}.png")
    pages.close()
    return " ".join(text), len(reader.pages)


def evaluate(c):
    results = {}
    source = ROOT/"evaluation/fiction.pdf"
    document(source)
    support = next(jobs("development"))[1]
    long = "Required:\n"+"\n".join(["Docker","Kubernetes","Linux","Git","GitHub","Bash","SQL","Python",
           "Prometheus","Grafana","FastAPI","REST APIs","Docker Compose","Jira","Kafka","Cassandra","Log analysis",
           "Ticketing systems","Networking","Data engineering","Machine learning","Spreadsheets","CI/CD"])
    for name, job in (("support",support), ("devops",long), ("data","Required: SQL and Python\nKafka"),
                      ("empty","Benefits include lunch."), ("unresolved","Excellent knowledge of SQL"),
                      ("unicode","Required: Python and SQL"), ("long",long)):
        resume = ("fiction.pdf",source.read_bytes())
        if name in ("unicode","long"):
            resume = ("resume.txt", "Projects\nCafé – Résumé\n- Built Python services with C++ C# .NET Node.js CI/CD "
                      "HTTP/HTTPS PostgreSQL and Kafka-compatible tooling "+("calibration "*230 if name=="long" else "")+
                      "endmarker.")
        response = c.post(BASE, files={"resume":resume},data={"job_text":job,"extraction_mode":"local"})
        assert response.status_code==201, response.text[:100]
        a = response.json()
        key = a["analysis_id"]
        url = BASE+"/"+key
        body = dict(analysis_id=key,revision=0)

        def export(title, options, kind="alignment"):
            start = perf_counter()
            r = c.post(url+"/reports/"+kind,json=options)
            ms = (perf_counter()-start)*1000
            assert r.status_code==200, (title,r.text[:120])
            path = ROOT/(kind+"_reports")/(title+".pdf")
            path.write_bytes(r.content)
            text, count = inspect(path)
            assert key not in text and "preview_token" not in text and "Revision "+str(options["revision"]) in text
            if kind=="alignment":
                for section in ("Requirement overview","Requirement assessment","Evidence and strengths",
                                "Gaps and next actions","Recommendations","Method and limitations"):
                    assert section in text
                for field in ("assessable_alignment","coverage","lower","upper"):
                    value = a["alignment"][field]
                    assert ("Unavailable" if value is None else f"{value*100:.2f}%") in text
                assert f"{len(a['results'])} active requirements" in text
                for row in a["results"]:
                    req = row["requirement"]
                    assert req["priority"].capitalize()+" / "+row["outcome"].replace("_"," ").capitalize() in text
                    for member in row["members"]:
                        for candidate in member["candidates"]:
                            ref = candidate["evidence_id"]
                            assert ref in {e["evidence_id"] for e in a["evidence"]}
                            assert ref+" "+candidate["method"].capitalize() in text
            results[title] = dict(pages=count, bytes=len(r.content), ms=round(ms,2))
            return text

        text = export(name,dict(body,evidence=True,sources=True))
        assert "No recommendations generated" in text
        if name=="empty":
            assert not a["results"] and "No active requirements" in text
        if name=="unresolved":
            assert "Unverified" in text
        if name in ("unicode","long"):
            for token in ("Café","C++","C#",".NET","Node.js","CI/CD","HTTP/HTTPS","endmarker"):
                assert token in text, token
        if name=="support":
            assert "Orbit Relay" in text and "Orbit Relay" not in export("private",body)
            rec = c.post(url+"/recommendations",json={}).json()
            advice = export("advice",dict(body,advice=True))
            assert rec["recommendations"] and rec["recommendations"][0]["title"] in advice
        if name in ("support","devops"):
            weeks = 4 if name=="support" else 12
            v = c.post(url+"/roadmap",json=dict(body,plan_id=None,version=0,preferences=dict(
                weeks=weeks,hours=5,role="Application support" if weeks==4 else "DevOps"))).json()
            spec = dict(body,plan_id=v["plan_id"],version=0)
            v = c.patch(url+"/roadmap/tasks/T1",json=dict(spec,change=dict(
                status="COMPLETED",studied=2,note="Private study diary"))).json()
            spec.update(version=1)
            report = export(name+"-plan",spec,"roadmap")
            assert "Private study diary" not in report and "1 completed session ·" in report
            assert str(v["progress"]["percent"])+"%" in report
            for week in range(1,weeks+1):
                hours = sum(t["hours"] for t in v["plan"]["tasks"] if t["week"]==week)
                assert f"Week {week} / {hours} of 5 h" in report
            assert all(r["check"] in report for r in v["plan"]["resources"])
            if name=="support":
                a = c.post(url+"/requirements/revise",json=dict(analysis_id=key,expected_revision=0,
                    changes=[dict(action="exclude",target="R1")])).json()
                assert a["review"]["revision"]==1
                assert "No recommendations generated" in export("revised",dict(body,revision=1,advice=True))
                assert c.post(url+"/reports/roadmap",json=spec).status_code==409
        assert c.delete(url).status_code == 204
        assert c.post(url+"/reports/alignment",json=body).status_code == 404
    return results


if __name__=="__main__":
    import torch
    torch.set_num_threads(3)
    assert os.getenv("HF_HUB_OFFLINE")=="1"
    for folder in ("design","alignment_reports","roadmap_reports","evaluation"):
        (ROOT/folder).mkdir(parents=True,exist_ok=True)
    with patch("http.client.HTTPSConnection",side_effect=AssertionError()) as guard, TestClient(
            create_app(),base_url="http://127.0.0.1") as client:
        measurements=evaluate(client)
        guard.assert_not_called()
    (ROOT/"evaluation/pdf.json").write_text(json.dumps(measurements,indent=2))
    print(measurements)
