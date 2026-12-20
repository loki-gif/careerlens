"""Offline synthetic replay and small local timing samples, isolated from previous outputs."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from math import ceil
import os
from statistics import median
import sys
from time import perf_counter
from unittest.mock import patch

from .audit111 import ROOT, save

A = "/api/v1/analyses"


def summary(samples):
    return {key: dict(n=len(v), median=round(median(v), 2),
                      p95=round(sorted(v)[ceil(.95*len(v))-1], 2), maximum=round(max(v), 2))
            for key, v in samples.items()}


def elapsed(start):
    return (perf_counter()-start)*1000


def memory():
    if sys.platform == "win32":
        import ctypes as ct
        class Counters(ct.Structure):
            _fields_ = [("cb",ct.c_uint32), ("faults",ct.c_uint32), ("peak",ct.c_size_t),
                        ("working",ct.c_size_t), ("other",ct.c_size_t*8)]
        counters = Counters()
        if ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(counters),ct.sizeof(counters)):
            return round(counters.peak/2**20, 1)
    return None


def benchmark():
    start = perf_counter()
    from backend.app.main import app
    from fastapi.testclient import TestClient
    from src import analysis_service, hybrid_matching, semantic_matching
    from src.config import MODEL_NAME
    import torch
    torch.set_num_threads(3)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert client.get("/health").status_code == 200
        results = dict(import_to_health_ms=round(elapsed(start), 2))
        start = perf_counter()
        model = semantic_matching._load_model(MODEL_NAME)
        results["cold_model_ms"] = round(elapsed(start), 2)
        words = "SQL Python Docker Kafka Kubernetes PostgreSQL Git Linux Java Azure Terraform Jenkins".split()

        def inputs(count):
            resume = "Projects\nOrder processing\n"+"\n".join(
                f"- Built {words[i%len(words)]} tools to validate shipment records for warehouse {i}."
                for i in range(count))
            job = "Required qualifications:\n"+"\n".join(
                f"- Experience with {w}." for w in words[:min(count,12)])
            return dict(files={"resume":("lab.txt",resume)}, data={"job_text":job,"extraction_mode":"local"})

        def timed(label, fn):
            def measured(*args, **kwargs):
                then = perf_counter()
                result = fn(*args, **kwargs)
                totals[label] += elapsed(then)
                return result
            return measured

        with ExitStack() as stack:
            for mod, attr in [(analysis_service,"extract_job"), (analysis_service,"hybrid_match"),
                              (analysis_service,"score_analysis"), (hybrid_matching,"assess"), (model,"encode")]:
                stack.enter_context(patch.object(mod, attr, timed(attr,getattr(mod,attr))))
            for label, n in (("small",3), ("medium",18), ("large",75)):
                args = inputs(n)
                samples = defaultdict(list)
                for _ in range(5):
                    totals = defaultdict(float)
                    response = timed("analysis",client.post)(A, **args)
                    assert response.status_code == 201, response.status_code
                    analysis = response.json()
                    key = analysis["analysis_id"]
                    url = A+"/"+key
                    identity = dict(analysis_id=key, revision=0)
                    stages = dict(totals)
                    for step, method, path, data in [
                        ("recommend",client.post,"/recommendations",{}),
                        ("roadmap",client.post,"/roadmap",dict(identity,plan_id=None,version=0,preferences={})),
                        ("json",client.get,"/export?revision=0",None),
                        ("pdf",client.post,"/reports/alignment",identity)]:
                        r = timed(step,method)(url+path, **({} if data is None else dict(json=data)))
                        assert r.status_code == 200, (step, r.status_code)
                        stages[step] = totals[step]
                    assert client.delete(url).status_code == 204
                    for k,v in stages.items():
                        samples[k].append(v)
                results[label] = dict(resume_chars=len(args["files"]["resume"][1]),
                                      job_chars=len(args["data"]["job_text"]),
                                      requirements=len(analysis["results"]), evidence=len(analysis["evidence"]),
                                      ms=summary(samples))
                save("performance/bench", results)

        def run(_):
            start = perf_counter()
            r = client.post(A, **inputs(18))
            return r, elapsed(start)
        start = perf_counter()
        with ThreadPoolExecutor(3) as pool:
            rows = list(pool.map(run,range(6)))
        duration = perf_counter()-start
        ok = [t for r,t in rows if r.status_code == 201]
        busy = [r for r,t in rows if r.status_code == 503 and r.json()["error"]["code"] == "BUSY"]
        results["concurrency"] = dict(workers=3, completed=len(ok), rejected=len(busy),
                                     failed=len(rows)-len(ok)-len(busy),
                                     completed_per_second=round(len(ok)/duration,2),
                                     ms=summary({"successful":ok}))
        for r,_ in rows:
            if r.status_code == 201:
                assert client.delete(A+"/"+r.json()["analysis_id"]).status_code == 204
        assert not app.state.store.entries
        results["peak_working_MiB"] = memory()
        results["model_loads"] = semantic_matching._load_model.cache_info().misses
        save("performance/bench", results)
        assert len(ok)+len(busy)==6 and results["model_loads"]==1
        print(results["concurrency"])


def replay():
    from . import evaluate9 as schedule, evaluate10 as pdf
    from backend.app.main import create_app
    from fastapi.testclient import TestClient
    import torch
    torch.set_num_threads(3)
    schedule.ROOT = ROOT/"regression"
    schedule.evaluate()
    revisions = schedule.regress()
    pdf.ROOT = ROOT/"regression/pdf"
    for folder in ("design","alignment_reports","roadmap_reports","evaluation"):
        (pdf.ROOT/folder).mkdir(parents=True,exist_ok=True)
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        measurements = pdf.evaluate(client)
    save("regression/checks", dict(revisions=revisions, pdf=measurements))
    print("reports",len(measurements),"pages",sum(m["pages"] for m in measurements.values()))


if __name__ == "__main__":
    assert os.environ.get("HF_HUB_OFFLINE")=="1" and not os.environ.get("GROQ_API_KEY")
    with patch("http.client.HTTPSConnection", side_effect=AssertionError("external transport")) as guard:
        {"benchmark":benchmark, "replay":replay}[sys.argv[1]]()
        guard.assert_not_called()
        save("privacy/"+sys.argv[1], dict(https_attempts=guard.call_count))
