"""Measure the published proxy, then run a separate backend smoke with --network none."""
import json
import subprocess
from .container112 import docker
from .evaluate112 import measure, save

# This input is piped to a disposable container. No host files are mounted.
OFFLINE = """
from time import perf_counter
from statistics import median
import json
from backend.container import app
from fastapi.testclient import TestClient
times=[]
for i in range(5):
    t=perf_counter()
    vectors=app.state.model.encode(["Python","SQL","Docker"],show_progress_bar=False)
    assert vectors.shape==(3,384)
    times.append((perf_counter()-t)*1000)
with TestClient(app,base_url="http://127.0.0.1") as c:
    base="/api/v1/analyses"
    r=c.post(base,files={"resume":("test.txt","Projects\\nLab\\n- Built Python services for invoices.")},
             data={"job_text":"Required: Python and SQL","extraction_mode":"local"})
    assert r.status_code==201, r.status_code
    data=r.json()
    assert data["metadata"]["extraction"]["method"]=="local" and data["results"]
    key=data["analysis_id"]
    path=base+"/"+key
    identity=dict(analysis_id=key,revision=0)
    rec=c.post(path+"/recommendations",json={}).json()
    assert rec["actual_mode"]=="rule-based" and rec["recommendations"]
    v=c.post(path+"/roadmap",json=dict(identity,plan_id=None,version=0,preferences={})).json()
    assert v["plan"]["tasks"]
    assert c.get(path+"/export?revision=0").json()["alignment"]==data["alignment"]
    for kind,body in [("alignment",identity),("roadmap",dict(identity,plan_id=v["plan_id"],version=0))]:
        pdf=c.post(path+"/reports/"+kind,json=body)
        assert pdf.content.startswith(b"%PDF-") and pdf.content.rstrip().endswith(b"%%EOF")
    assert c.delete(path).status_code==204
print(json.dumps(dict(workflow="passed",network="none",encode_ms=times,median=median(times))))
"""


def main():
    ids = [docker("compose","ps","-q",service) for service in ("backend","frontend")]
    assert all(ids)
    with subprocess.Popen(["docker","stats","--format","{{json .}}",*ids],stdout=subprocess.PIPE,
                          text=True) as stats:
        try:
            measure(8080)
        finally:
            stats.terminate()
            output=stats.communicate(timeout=10)[0]
    rows=[]
    for line in output.splitlines():
        if "{" in line:
            data,_=json.JSONDecoder().raw_decode(line[line.index("{"):])
            rows.append({k:data[k] for k in ("Name","MemUsage","CPUPerc","PIDs")})
    if not rows:
        rows=[json.loads(line) for line in docker("stats","--no-stream","--format","{{json .}}",*ids).splitlines()]
    save("performance/stats",rows)
    print("samples",len(rows))
    result = subprocess.run(["docker","run","--rm","-i","--network","none","--read-only",
            "--cap-drop","ALL","--security-opt","no-new-privileges:true","--tmpfs",
            "/tmp:rw,nosuid,nodev,noexec,size=128m,mode=1777","--memory","2g","--cpus","2",
            "--pids-limit","128","careerlens-backend:local","python","-"],
            input=OFFLINE,text=True,capture_output=True,timeout=180)
    if result.returncode:
        raise RuntimeError(result.stderr[-500:])
    metrics=json.loads(result.stdout.splitlines()[-1])
    save("offline/none",metrics)
    print(metrics)


if __name__=="__main__":
    main()
