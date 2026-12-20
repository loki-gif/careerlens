"""Windows host checks for an isolated CareerLens Compose project. Synthetic inputs only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import json
import math
import re
import os
from pathlib import Path
import subprocess
from time import perf_counter

from . import audit111

ROOT = Path("outputs/phase112")
A = "/api/v1/analyses"
MARKER = "SyntheticCl112PrivacyMarker"


def save(name, data):
    target = ROOT/(name+".json")
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(json.dumps(data, indent=2), encoding="utf8")


def url(port):
    return f"http://127.0.0.1:{port}"


def client(port):
    import httpx
    return httpx.Client(base_url=url(port), timeout=200, trust_env=False)


def browser(stage, port):
    from . import browser73
    from .evaluate83 import jobs
    from .evaluate831 import document
    root = ROOT/"browser/docker"
    for folder in ("reports","performance","screenshots/"+stage):
        (root/folder).mkdir(parents=True, exist_ok=True)
    browser73.FIXTURES = root/"fixtures"
    browser73.prepare()
    document(browser73.FIXTURES/"wrapped.pdf")
    (browser73.FIXTURES/"support.txt").write_text(next(jobs("development"))[1], encoding="utf8")
    with client(port) as c:
        assert c.get("/ready").json()["dimensions"] == 384
        cfg = c.get("/api/v1/configuration").json()
        assert not cfg["external_extraction_configured"]
        assert (cfg["ttl_seconds"] == 3) == (stage == "expiry")
    env = dict(os.environ, CAREERLENS_BROWSER_SUITE="10-"+stage, CAREERLENS_RUN112="docker")
    subprocess.run(["node","e2e.mjs","nlp",str(port),str(port),str(cfg["ttl_seconds"]),"none"],
                   cwd="frontend",env=env,check=True)


def requests_for(count):
    words = "SQL Python Docker Kafka Kubernetes PostgreSQL Git Linux Java Azure Terraform Jenkins".split()
    resume = "Projects\nOrder processing\n"+"\n".join(
        f"- Built {words[i%len(words)]} tools to validate shipment records for warehouse {i}."
        for i in range(count))
    job = "Required qualifications:\n"+"\n".join(f"- Experience with {w}." for w in words[:min(count,12)])
    return dict(files={"resume":("lab.txt",resume)},data={"job_text":job,"extraction_mode":"local"})


def measure(port):
    from .evaluate111 import summary
    def run(n):
        start = perf_counter()
        r = c.post(A,**requests_for(n))
        return r, (perf_counter()-start)*1000

    with client(port) as c:
        times = {}
        for count in (3,18,75):
            times[str(count)] = []
            for _ in range(5):
                r, duration = run(count)
                assert r.status_code == 201, r.status_code
                times[str(count)].append(duration)
                assert c.delete(A+"/"+r.json()["analysis_id"]).status_code == 204
        start = perf_counter()
        with ThreadPoolExecutor(3) as pool:
            rows = list(pool.map(run,[18]*6))
        duration = perf_counter()-start
        ok = []
        for r,t in rows:
            if r.status_code == 201:
                ok.append(t)
                assert c.delete(A+"/"+r.json()["analysis_id"]).status_code == 204
            else:
                assert r.status_code == 503 and r.json()["error"]["code"] == "BUSY"
        assert ok
        data = dict(analysis_ms=summary(times),completed=len(ok),rejected=6-len(ok),
                    concurrency=summary({"success":ok}),throughput=round(len(ok)/duration,2))
        save("performance/proxy",data)
        print(data)


def compare(left,right,location=""):
    if isinstance(left,float) and isinstance(right,(int,float)):
        assert math.isclose(left,right,abs_tol=1e-5,rel_tol=1e-5), (location,left,right)
    elif isinstance(left,dict):
        assert left.keys()==right.keys(), location
        for key in left:
            compare(left[key],right[key],location+"/"+key)
    elif isinstance(left,list):
        assert len(left)==len(right),location
        for i,(x,y) in enumerate(zip(left,right)):
            compare(x,y,f"{location}/{i}")
    else:
        assert left==right, location


def experience(c, ext, root):
    from src.evaluate_documents import write_file
    from .evaluate83 import jobs
    from .evaluate831 import document
    source = root/("sample."+ext)
    if ext=="pdf":
        document(source)
        job = next(jobs("development"))[1]
    else:
        write_file(source, "Projects\nOrbit app\n- Built Python services to validate order data with SQL.")
        job = "Required qualifications:\nPython and SQL\nDocker or Kubernetes\nPreferred:\nAWS"
    response = c.post(A,files={"resume":(source.name,source.read_bytes())},
                      data={"job_text":job,"extraction_mode":"local"})
    assert response.status_code==201, (ext,response.status_code)
    a = response.json()
    key = a["analysis_id"]
    path = A+"/"+key
    try:
        assert a["metadata"]["extraction"]["method"]=="local"
        assert a["results"] and a["evidence"] and a["alignment"]["policy_version"]=="evidence-alignment/v1"
        assert any(candidate["similarity"]>0 for r in a["results"] for m in r["members"]
                   for candidate in m["candidates"])
        report = c.post(path+"/recommendations",json={}).json()
        identity = dict(analysis_id=key,revision=0)
        plan = c.post(path+"/roadmap",json=dict(identity,plan_id=None,version=0,
                      preferences=dict(weeks=4,hours=5))).json()["plan"]
        tasks = plan["tasks"]
        for week in range(1,5):
            assert sum(t["hours"] for t in tasks if t["week"]==week)<=5
        for res in plan["resources"]:
            indices = [i for i,t in enumerate(tasks) if t["milestone"]==res["id"]]
            assert indices and all(i<min(indices) for i,t in enumerate(tasks) if t["milestone"] in res["requires"])
        export = c.get(path+"/export?revision=0").json()
        assert export["recommendations"]==report
        for field in ("results","evidence","alignment"):
            assert a[field]==export[field]
        return dict(results=a["results"],evidence=a["evidence"],score=a["alignment"],
                    recommendations=[(v["category"],v["requirement_id"],v["evidence_refs"]) for v in report["recommendations"]],
                    tasks=tasks,resources=plan["resources"])
    finally:
        assert c.delete(path).status_code==204


def regression(port,native):
    from . import evaluate10 as pdf
    root = ROOT/"reports"/("native" if native else "docker")
    pdf.ROOT = root
    for folder in ("design","alignment_reports","roadmap_reports","evaluation"):
        (root/folder).mkdir(parents=True,exist_ok=True)
    with ExitStack() as stack:
        if native:
            import torch
            from backend.app.main import create_app
            from fastapi.testclient import TestClient
            torch.set_num_threads(3)
            c = stack.enter_context(TestClient(create_app(),base_url="http://127.0.0.1"))
        else:
            c = stack.enter_context(client(port))
        for ext in ("txt","docx","pdf"):
            result = experience(c,ext,root)
            save(f"reports/{root.name}/{ext}",result)
            if not native:
                compare(json.loads((root.parent/"native"/(ext+".json")).read_bytes()),
                        json.loads(json.dumps(result)),ext)
            print(root.name,ext,len(result["results"]),len(result["evidence"]))
        items = pdf.evaluate(c)
        save("reports/"+root.name+"/checks",items)
        print(len(items),"reports",sum(r["pages"] for r in items.values()),"pages")


def verify():
    audit111.ROOT = ROOT
    current = audit111.history()
    assert current==json.loads((ROOT/"baseline/history.json").read_bytes())
    previous = json.loads(Path("outputs/phase111/baseline/history.json").read_bytes())
    assert all(current[k]==v for k,v in previous.items())
    save("diagnostics/after",current)
    result = dict(unchanged=len(current),previous=len(previous))
    for mode in ("native","docker"):
        stages = set()
        scans = 0
        folder = ROOT/"browser"/mode/"reports"
        for stage in ("after","security","expiry"):
            r = json.loads((folder/(stage+"-browser.json")).read_bytes())["msedge"]
            assert r["status"]=="passed" and not any(r["axe"].values())
            if mode=="docker":
                assert r["blockedOrigins"]==0
            scans += len(r["axe"])
            stages.update(int(s.split()[0]) for s in r["steps"])
        assert stages==set(range(1,22)) and scans==20
        from pypdf import PdfReader
        for kind in ("alignment","roadmap"):
            assert PdfReader(folder/("browser-"+kind+".pdf")).pages[0].extract_text()
        checks = json.loads((ROOT/"reports"/mode/"checks.json").read_bytes())
        assert len(checks)==12
        result[mode] = dict(browser=len(stages),axe=scans,pages=sum(x["pages"] for x in checks.values()))
    # Compare complete logical text independently of PDF metadata and line wrapping.
    def logical(path):
        text = []
        for number,page in enumerate(PdfReader(path).pages,1):
            lines = [" ".join(line.split()) for line in page.extract_text().splitlines() if line.strip()]
            assert re.fullmatch(r"CareerLens \d{4}-\d{2}-\d{2} UTC / Revision \d+",lines[0])
            assert lines[1].startswith("PRIVATE / ") and lines[1].endswith(f" Page {number}")
            current = (lines[0].split("Revision ")[1],lines[1].rsplit(" Page ",1)[0])
            if number==1:
                identity = current
            assert current == identity
            text.extend(lines[2:])
        return identity,"".join("".join(text).split())

    files=list((ROOT/"reports/native").glob("*_reports/*.pdf"))
    assert len(files)==12
    differences=[]
    for source in files:
        name=source.relative_to(ROOT/"reports/native")
        if logical(source)!=logical(ROOT/"reports/docker"/name):
            differences.append(str(name))
    result["pdf_text_differences"]=differences
    save("diagnostics/results",result)
    print(result)
    assert not differences, "Inspect PDF body text differences"


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("operation",choices=["native","docker","after","expiry","security","verify","benchmark"])
    parser.add_argument("--port",type=int,default=8080)
    options=parser.parse_args()
    assert os.getenv("HF_HUB_OFFLINE")=="1" and not os.getenv("GROQ_API_KEY")
    op=options.operation
    if op in ("native","docker"):
        regression(options.port,op=="native")
    elif op=="verify":
        verify()
    elif op=="benchmark":
        measure(options.port)
    else:
        browser(op,options.port)
