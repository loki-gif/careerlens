"""Own one loopback API and Vite pair. Test substitutions never enter the application."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import json
import os
from pathlib import Path
import socket
import statistics
import subprocess
import sys
from time import perf_counter, sleep
from urllib.request import build_opener, ProxyHandler

OUT=Path("outputs/phase74")
FIXTURES=OUT/"fixtures"
HOST="127.0.0.1"


def prepare():
    from .phase73_cases import cases, RESUME
    from src.evaluate_documents import write_file
    from pypdf import PdfWriter
    FIXTURES.mkdir(exist_ok=True, parents=True)
    for ext in ["txt","pdf","docx"]:
        write_file(FIXTURES/("lab."+ext),"Projects\nBilling app\n- Built Python services for invoices.")
        write_file(FIXTURES/("role."+ext),"Required: Python and SQL")
    for _,name,(job,_) in list(cases())[:2]:
        (FIXTURES/(name+".txt")).write_bytes(job.encode())
    (FIXTURES/"group.txt").write_bytes(RESUME.encode())
    for name in ("scan","encrypted"):
        pdf=PdfWriter()
        pdf.add_blank_page(width=200,height=200)
        if name=="encrypted":
            pdf.encrypt("synthetic")
        pdf.write(FIXTURES/(name+".pdf"))


def serve(args):
    import uvicorn
    import torch
    torch.set_num_threads(3)
    from backend.app import main, errors
    from backend.app.settings import Settings
    from src.provider import Groq, RejectedResponse
    from src.recommendation_provider import GroqGenerator
    from src.recommendation_validation import local_plan
    from src import analysis_service, semantic_matching
    from .phase73_cases import cases, Scripted

    if args.mode=="live":
        # Gate the real transport even if another local client contacts this test server.
        import threading
        from src.provider import ExtractionError
        from src.dynamic_requirement_extraction import source_lines
        pinned=[{n:s.text for n,s in source_lines(job)} for _,_,(job,_) in list(cases())[:2]]
        send=Groq._complete
        lock=threading.Lock()
        ledger={"calls":0,"next":0.,"blocked":False}

        def authorized(self,data,prompt,schema,name,timeout):
            if name=="job":
                permitted=args.permission=="job" and any(
                    all(d.get(i)==v for i,v in data.items()) for d in pinned)
            else:
                permitted=(args.permission=="resume" and data["requirement"].lower() in ("python","sql")
                           and all(e["text"].strip("- ")=="Built Python services for invoices."
                                   for e in data["evidence"]))
            if not permitted:
                raise ExtractionError("Unpinned live context")
            with lock:
                if ledger["blocked"] or ledger["calls"]>=7:
                    raise ExtractionError("Live test limit exceeded")
                sleep(max(0,ledger["next"]-perf_counter()))
                ledger["calls"]+=1
                try:
                    return send(self,data,prompt,schema,name,timeout)
                except ExtractionError:
                    ledger["blocked"]=True
                    raise
                finally:
                    ledger["next"]=perf_counter()+8
        Groq._complete=authorized

    if args.mode in ("controlled","nlp"):
        # Fail closed even if a future test forgets to stub a transport.
        def forbidden(*_):
            raise AssertionError("External transport disabled")
        Groq._complete=forbidden
        os.environ["GROQ_API_KEY"]="synthetic-test-only"
        labels={}
        for _,_,(_,group) in list(cases())[:2]:
            labels.update(group)

        def record(kind):
            with (OUT/"reports/calls.log").open("a") as stream:
                print(kind,file=stream)

        def extract(self,lines):
            record("job")
            self.events=[{}]
            if "MALFORMED" in lines.values() or "FAIL SECTION" in lines.values():
                raise RejectedResponse("Malformed provider response")
            if "SLOW" in lines.values():
                sleep(2)
            if args.mode=="nlp":
                assert lines=={3:"Experience with NimbusForge"}
                return {"requirements":[dict(line=3,skills=["NimbusForge"],relationship="SINGLE",
                    category="TOOL_OR_PLATFORM",duration=None,proficiency=None,priority="REQUIRED")]}
            payload = Scripted(labels).extract(lines)
            if "CORRECTION LAB Engineer" in lines.values():
                payload["requirements"][0]["relationship"] = "ANY_OF"
            return payload

        def generate(self,ctx):
            record("rag")
            self.client.events=[{}]
            return local_plan(ctx)

        Groq.extract=extract
        GroqGenerator.generate=generate

    def measured(name,fn):
        def run(*a,**kw):
            start=perf_counter()
            result=fn(*a,**kw)
            with (OUT/"performance"/(args.mode+".jsonl")).open("a") as f:
                print(json.dumps([name,round(1000*(perf_counter()-start),3)]),file=f)
            return result
        return run
    semantic_matching._load_model=measured("model lookup",semantic_matching._load_model)
    analysis_service.hybrid_match=measured("hybrid retrieval",analysis_service.hybrid_match)
    original=main.document
    def document(upload,*a):
        return measured("parse "+Path(upload.filename).suffix.lower(),original)(upload,*a)
    main.document=document
    # Only the isolated harness allows the selected alternate test origin.
    origins = (f"http://{HOST}:{args.web}",)
    app=main.create_app(Settings(ttl_seconds=args.ttl, origins=origins))
    import threading
    server=uvicorn.Server(uvicorn.Config(app,host=HOST,port=args.api,access_log=False))
    def shutdown():
        sys.stdin.buffer.read(1)
        server.should_exit=True
    threading.Thread(target=shutdown,daemon=True).start()
    server.run()


def stop(proc):
    if proc.poll() is None:
        if proc.stdin:
            proc.stdin.close()
        else:
            proc.terminate()
        proc.wait(15)


def launch(args):
    if args.api==args.web or not all(1024<=p<=65535 for p in (args.web,args.api)):
        raise ValueError("Choose two different nonprivileged ports")
    for port in (args.api,args.web):
        with socket.socket() as probe:
            probe.bind((HOST,port))
    for folder in ["screenshots","performance","traces","reports","live"]:
        (OUT/folder).mkdir(exist_ok=True,parents=True)
    prepare()
    if args.phase10:
        (OUT/"screenshots"/args.phase10).mkdir(exist_ok=True)
    if args.mode in ("controlled","nlp"):
        (OUT/"reports/calls.log").write_text("")
    env=dict(os.environ,HF_HUB_OFFLINE="1",VITE_API_URL=f"http://{HOST}:{args.api}")
    if args.phase112:
        env["CAREERLENS_RUN112"] = "native"
    elif args.phase111:
        env["CAREERLENS_RUN111"] = "1"
    if args.phase83:
        from .evaluate83 import jobs, RAW
        from src.evaluate_documents import write_file
        write_file(FIXTURES/"wrapped.pdf",RAW)
        (FIXTURES/"support.txt").write_text(next(jobs("development"))[1],encoding="utf8")
        env["CAREERLENS_BROWSER_SUITE"]="10-"+args.phase10 if args.phase10 else "9" if args.phase9 else "831" if args.phase831 else "83"
        if args.phase831:
            from .evaluate831 import document
            document(FIXTURES/"wrapped.pdf")
    elif args.phase82:
        env["CAREERLENS_BROWSER_SUITE"]="82"
    elif args.phase811:
        env["CAREERLENS_BROWSER_SUITE"]="811"
    else:
        env.pop("CAREERLENS_BROWSER_SUITE",None)
    if args.mode!="live":
        env.pop("GROQ_API_KEY",None)
    if args.mode == "live":
        from .evaluate74 import identities
        env["CAREERLENS_FIXTURES"] = json.dumps(identities())
    results={}
    http=build_opener(ProxyHandler({}))
    with ExitStack() as stack:
        for label,command,cwd,endpoint in [
            ("backend",[sys.executable,"-m","scripts.browser73",*sys.argv[1:],"--serve"],".",env["VITE_API_URL"]+"/health"),
            ("frontend",["node","node_modules/vite/bin/vite.js","--port",str(args.web),"--host",HOST,*(["--bypass-lock"] if args.phase831 else [])],"frontend",f"http://{HOST}:{args.web}")]:
            start=perf_counter()
            log=stack.enter_context((OUT/"reports"/(args.mode+"-"+label+".log")).open("w"))
            proc=subprocess.Popen(command,cwd=cwd,env=env,stdout=log,stderr=log,
                                  stdin=subprocess.PIPE if label=="backend" else None,
                                  creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            stack.callback(stop,proc)
            env.pop("GROQ_API_KEY",None)
            while proc.poll() is None and perf_counter()-start<150:
                try:
                    with http.open(endpoint,timeout=1) as response:
                        if response.status==200:
                            break
                except OSError:
                    sleep(.2)
            else:
                raise RuntimeError(label+" did not start")
            results[label]=round(1000*(perf_counter()-start),3)
        (OUT/"performance"/(args.mode+"-startup.json")).write_text(json.dumps(results))
        subprocess.run(["node","e2e.mjs",args.mode,str(args.web),str(args.api),str(args.ttl),args.permission],
                       check=True,cwd="frontend",env=env)


def summarize():
    from .evaluate74 import replay
    if OUT.name=="phase74":
        replay()
    for path in (OUT/"performance").glob("*.jsonl"):
        groups=defaultdict(list)
        for line in path.read_text().splitlines():
            name,ms=json.loads(line)
            groups[name].append(ms)
        stats={key:dict(n=len(v),minimum=min(v),median=statistics.median(v),maximum=max(v))
               for key,v in groups.items()}
        path.with_suffix(".json").write_text(json.dumps(stats,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=["local","controlled","live","nlp"],default="controlled")
    parser.add_argument("--api",type=int,default=8173)
    parser.add_argument("--web",type=int,default=5273)
    parser.add_argument("--ttl",type=int,default=900)
    parser.add_argument("--permission",choices=["none","job","resume"],default="none")
    parser.add_argument("--serve",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--report-only",action="store_true")
    parser.add_argument("--phase811", action="store_true")
    parser.add_argument("--phase82", action="store_true")
    parser.add_argument("--phase83",action="store_true")
    parser.add_argument("--phase831",action="store_true")
    parser.add_argument("--phase9",action="store_true")
    parser.add_argument("--phase10", choices=("before","after","expiry"))
    parser.add_argument("--phase111", choices=("after", "expiry", "security"))
    parser.add_argument("--phase112", choices=("after", "expiry", "security"))
    args=parser.parse_args()
    if args.phase112:
        args.phase111 = args.phase112
    if args.phase111:
        args.phase10 = args.phase111
    args.phase9 |= bool(args.phase10)
    args.phase831 |= args.phase9
    args.phase83 |= args.phase831
    if args.phase83 and (args.mode!="nlp" or args.phase82 or args.phase811):
        parser.error("Phase 8.3 is offline only")
    if args.phase82 and (args.mode!="nlp" or args.phase811):
        parser.error("Use --mode nlp --phase82 alone for controlled review")
    if args.phase811 and args.mode!="nlp":
        parser.error("Phase 8.1.1 browser tests are controlled only")
    if args.mode=="nlp":
        OUT=Path("outputs/phase112/browser/native" if args.phase112 else "outputs/phase111/browser" if args.phase111 else "outputs/phase10" if args.phase10 else "outputs/phase9" if args.phase9 else "outputs/phase831" if args.phase831 else "outputs/phase83" if args.phase83 else "outputs/phase82" if args.phase82 else "outputs/phase811" if args.phase811 else "outputs/phase81")
        FIXTURES=OUT/"fixtures"
    if args.mode=="live" and not args.serve and not args.report_only:
        if any((OUT/"live"/name).exists() for name in
               (["short.json","devops.json"] if args.permission=="job" else ["resume.json"])):
            parser.error("Preserve existing live results in a separate archive before starting another run.")
    if args.report_only:
        summarize()
    elif args.mode=="live" and (os.getenv("CAREERLENS_LIVE")!="1" or not os.getenv("GROQ_API_KEY")
                                or args.permission=="none"):
        parser.error("Live mode needs credentials, CAREERLENS_LIVE=1 and a separate permission.")
    elif args.serve:
        serve(args)
    else:
        try:
            launch(args)
        finally:
            summarize()
