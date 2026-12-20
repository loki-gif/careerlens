"""Exercise only the local Compose demo and a fresh disposable project."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from time import perf_counter, sleep

from .audit111 import advisory
from .evaluate112 import A, ROOT, MARKER, client, save, browser

TEST = "careerlens112check"
PORT = 18082


def docker(*args, env=None, stdin=None):
    return subprocess.run(["docker",*args],input=stdin,text=True,capture_output=True,
                          check=True,env=env,timeout=300).stdout.strip()


def context():
    # Inspect BuildKit's filtered context, without copying its files to an image layer.
    base = Path("backend/Dockerfile").read_text().split()[1]
    recipe = f"""FROM {base} AS inventory
RUN --mount=type=bind,source=.,target=/context cd /context && find . -type f | sort > /files.txt
FROM scratch
COPY --from=inventory /files.txt /
"""
    dest = ROOT/"configuration/context"
    docker("build","-f","-","--output",f"type=local,dest={dest}",".",stdin=recipe)
    files = (dest/"files.txt").read_text().splitlines()
    tracked = set(subprocess.check_output(["git","ls-files"],text=True).splitlines())
    for path in files:
        name = path.removeprefix("./")
        assert name in tracked
        assert not re.search(r"(\.env|\.git|node_modules|outputs/|uploads/|\.pdf|\.docx|\.safetensors|\.venv)",name,re.I)
    assert "./frontend/package-lock.json" in files and "./docker/model.json" in files
    print("audited context files",len(files))


def dependencies():
    rows = json.loads((ROOT/"configuration/packages.json").read_bytes())
    pins = Path("docker/requirements-linux.lock").read_text().splitlines()
    expected = {line.split()[0].lower() for line in pins if "==" in line}
    expected.add("torch==2.15.0+cpu")
    expected.add(Path("docker/pip.lock").read_text().split()[0])
    installed = {f"{d['name']}=={d['version']}".lower() for d in rows}
    assert expected == installed and not any("nvidia" in n for n in installed)
    # The CPU wheel is hosted by PyTorch. Consult PyPI for the public release number.
    queries = [(d["name"],d["version"].split("+")[0]) for d in rows]
    with ThreadPoolExecutor(4) as pool:
        result = {n+"=="+v:a for (n,v),a in zip(queries,pool.map(advisory,queries))}
    save("security/python",result)
    print(len(expected),len(installed),[k for k,v in result.items() if v])


def inspect():
    checks = {}
    for service in ("frontend","backend"):
        cid = docker("compose","ps","-q",service)
        obj, = json.loads(docker("inspect",cid))
        host = obj["HostConfig"]
        env = obj["Config"]["Env"]
        assert not any(v.startswith("GROQ_API_KEY=") for v in env)
        assert obj["State"]["Health"]["Status"]=="healthy" and not obj["State"]["OOMKilled"]
        assert host["ReadonlyRootfs"] and host["CapDrop"]==["ALL"]
        assert "no-new-privileges:true" in host["SecurityOpt"]
        assert host["Memory"]==host["MemorySwap"]>0 and host["NanoCpus"]>0 and host["PidsLimit"]>0
        assert "size=" in host["Tmpfs"]["/tmp"] and not any(m["Type"] in ("volume","bind") for m in obj["Mounts"])
        uid = int(docker("exec",cid,"id","-u"))
        assert uid>0
        ports = host["PortBindings"] or {}
        if service=="backend":
            assert not ports and len(obj["NetworkSettings"]["Networks"])==1
            net = next(iter(obj["NetworkSettings"]["Networks"]))
            assert docker("network","inspect",net,"--format","{{.Internal}}")=="true"
            routes = docker("exec",cid,"cat","/proc/net/route")
            assert all(r.split()[1]!="00000000" for r in routes.splitlines()[1:])
            docker("exec",cid,"python","-c",
                   "import socket,errno; s=socket.socket(type=socket.SOCK_DGRAM); "
                   "assert s.connect_ex(('192.0.2.1',443))==errno.ENETUNREACH")
            files = docker("exec",cid,"find","/app","/opt/minilm","-type","f")
            assert not re.search(r"(\.env|\.pdf|\.docx|/outputs/|\.git/|\.bin$|\.pkl$)",files,re.M)
            hashes = json.loads(Path("docker/model.json").read_bytes())
            actual = docker("exec",cid,"sha256sum",*["/opt/minilm/"+name for name in hashes])
            assert [l.split()[0] for l in actual.splitlines()] == list(hashes.values())
        else:
            assert list(ports)==["8080/tcp"] and ports["8080/tcp"]==[dict(HostIp="127.0.0.1", HostPort="8080")]
            files = docker("exec",cid,"find","/site","-type","f")
            assert ".map" not in files and ".env" not in files
            docker("exec",cid,"sh","-ec","! command -v node; ! grep -r -E '127[.]0[.]0[.]1:8000|GROQ_API_KEY' /site")
        save("configuration/"+service+"-files",files.splitlines())
        image, = json.loads(docker("image","inspect",obj["Image"]))
        history = docker("history","--no-trunc","--format","{{.CreatedBy}}",obj["Image"])
        assert "GROQ_API_KEY" not in history and MARKER not in history
        checks[service]=dict(uid=uid, image=obj["Image"],bytes=image["Size"],ports=ports,
                             health=obj["State"]["Health"]["Status"],
                             **{k:host[k] for k in ("ReadonlyRootfs","CapDrop","SecurityOpt","Memory",
                                                   "MemorySwap","PidsLimit","Tmpfs","NanoCpus")})
    with client(8080) as c:
        assert c.get("/health").json()["status"]=="ok"
        assert c.get("/ready").json()["dimensions"]==384
        assert c.get("/health",headers={"origin":"https://example.invalid"}).status_code==403
        assert c.get("/",headers={"host":"example.invalid"}).status_code==403
        cfg = c.get("/api/v1/configuration")
        assert cfg.json()["ttl_seconds"]==900 and "GROQ_API_KEY" not in cfg.text
        assert not cfg.json()["external_extraction_configured"]
        assert cfg.headers["cache-control"]=="no-store"
        key = submit(c)
        assert c.delete(A+"/"+key).status_code==204 and c.get(A+"/"+key).status_code==404
    # No full log or environment dumps in diagnostic files.
    for service in checks:
        cid = docker("compose","ps","-q",service)
        logs = subprocess.run(["docker","logs",cid],capture_output=True,check=True)
        combined = logs.stderr+logs.stdout
        assert all(s.encode() not in combined for s in (MARKER,key,"GROQ_API_KEY"))
        matches = docker("exec",cid,"sh","-c",f"grep -rl '{MARKER}' /tmp || test $? -eq 1")
        assert not matches
        if service=="backend":
            assert not docker("exec",cid,"find","/tmp","-name","career-*")
    save("security/inspect",checks)
    print({s:(v["bytes"],v["uid"]) for s,v in checks.items()})


def submit(c):
    r=c.post(A,files={"resume":("sample.txt","Projects\nTest\n- Built Python services for "+MARKER)},
             data={"job_text":"Required: Python","extraction_mode":"local"})
    assert r.status_code==201 and MARKER in r.text
    return r.json()["analysis_id"]


def missing_model():
    # Mask the image directory only in a new, disposable networkless process.
    run = subprocess.run(["docker","run","--rm","--network","none","--read-only",
                          "--tmpfs","/tmp:size=128m,mode=1777","--tmpfs","/opt/minilm:ro,size=1m",
                          "--cap-drop","ALL","--memory","2g","--cpus","2",
                          "careerlens-backend:local"],timeout=90,capture_output=True)
    assert run.returncode and b"Local readiness failed" in run.stderr
    save("offline/missing-model",dict(startup_rejected=True,exit_code=run.returncode))


def lifecycle():
    import socket
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",PORT))
    assert not docker("ps","-aq","--filter","label=com.docker.compose.project="+TEST)
    assert not docker("network","ls","-q","--filter","label=com.docker.compose.project="+TEST)
    env = dict(os.environ,CAREERLENS_PORT=str(PORT),CAREERLENS_TTL_SECONDS="900")
    def compose(*args):
        return docker("compose","-p",TEST,*args,env=env)

    def wait_ready():
        for _ in range(120):
            try:
                with client(PORT) as c:
                    if c.get("/ready").status_code==200:
                        return
            except OSError:
                pass
            except Exception as exc:
                if type(exc).__name__ not in {"ConnectError","ReadError","RemoteProtocolError"}:
                    raise
            sleep(1)
        raise RuntimeError("Readiness timeout")

    result={}
    try:
        start=perf_counter()
        compose("up","--no-build","-d","--wait","--wait-timeout","150")
        wait_ready()
        result["start_seconds"]=round(perf_counter()-start,2)
        with client(PORT) as c:
            key=submit(c)
        start=perf_counter()
        compose("restart","--no-deps","backend")
        wait_ready()
        result["restart_seconds"]=round(perf_counter()-start,2)
        with client(PORT) as c:
            assert c.get(A+"/"+key).status_code==404
            fresh=submit(c)
        result["restart_cleared"]=True
        env["CAREERLENS_TTL_SECONDS"]="3"
        compose("up","--no-build","-d","--wait","--wait-timeout","150")
        wait_ready()
        with client(PORT) as c:
            assert c.get(A+"/"+fresh).status_code==404
            old=submit(c)
            sleep(4)
            assert c.get(A+"/"+old+"/export").status_code==404
        result["recreation_and_expiry"]=True
        browser("expiry",PORT)
        compose("stop")
        compose("start")
        wait_ready()
        with client(PORT) as c:
            assert c.delete(A+"/"+submit(c)).status_code==204
        result["stop_start"]=True
    finally:
        compose("down")
    save("offline/lifecycle",result)
    print(result)


if __name__=="__main__":
    assert not os.getenv("GROQ_API_KEY")
    {"missing":missing_model,"context":context,"inspect":inspect,"dependencies":dependencies,"lifecycle":lifecycle}[sys.argv[1]]()
