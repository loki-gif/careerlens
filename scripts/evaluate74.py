"""Read-only historical replay and controlled synthetic evaluation. No provider transport."""
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path

from src.benchmark import save, identity
from src.extraction import extract_job
from src.provider import ExtractionError
from .grounding import form_text
from .metrics74 import aggregate, pair, VERSION
from .phase73_cases import cases, Scripted

OUT = Path("outputs/phase74")
OLD = Path("outputs/phase73/live")
HISTORICAL = {
    "short": "6a89c06014afd92b525f6e2c4b4715a5bc8d97976a649943ba64323455ebf1c8",
    "devops": "df89b6f111e3cd52c9c2a1fd924bcf4caf5b339dcff492e766f3649678667903",
    "resume": "6f7db0249fbd6f7011f98c5901e68d4b71af76e6588c121bed4f4e405450fda0",
}
JOBS = {k:v for _,k,v in list(cases())[:2]}
INVALID = "INVALID_OR_INCOMPATIBLE_ARTIFACT"


def write(path, data):
    path.parent.mkdir(exist_ok=True,parents=True)
    save(path,data)


def identities():
    ids = {k:identity("dynamic",k,job.encode()) for k,(job,_) in JOBS.items()}
    ids["resume"] = dict(model=os.getenv("GROQ_RAG_MODEL","openai/gpt-oss-20b"),
                         version="plan-v2", code=sha256(b"".join(Path(p).read_bytes() for p in
                         ("src/recommendation_provider.py","src/rag_service.py",
                          "src/recommendation_validation.py","src/recommendation_retrieval.py",
                          "scripts/browser73.py","frontend/e2e.mjs"))).hexdigest())
    return ids


def inspect_file(path, name, expected, historical=False):
    if not path.exists():
        return dict(status="NOT_REQUESTED" if historical else "PENDING_AUTHORIZATION"), None
    raw = path.read_bytes()
    info = dict(path=str(path),sha256=sha256(raw).hexdigest(),status=INVALID)
    try:
        data = json.loads(raw)
        if historical:
            if info["sha256"] != HISTORICAL[name]:
                return info,None
        elif data.get("identity") != expected:
            return info,None
        if name=="resume":
            if not historical and (data["mode"]!="rag" or data["fallback"] or
                    data["model"]!=expected["model"] or len(data["review"])!=data["accepted"]):
                return info,None
            info.update(status="COMPLETED",aggregate_only=historical,requests=data["requests"],
                        accepted=data["accepted"],abstained=data["abstained"],usage=data["usage"])
            return info,None
        meta = data["extraction"]
        job,labels = JOBS[name]
        if (meta["method"]!="dynamic" or meta["provider"]!="groq" or meta["fallback"]
                or meta["model"]!=("openai/gpt-oss-20b" if historical else expected["model"])
                or meta["accepted"]!=len(data["requirements"])
                or meta["status"] not in ("PARTIAL_EXTRACTION","REVIEW_RECOMMENDED","ALL_PLANNED_SECTIONS_PROCESSED")):
            return info,None
        if historical:
            # Phase 7.3 had no semantic correction pass. All rejected rows remained unresolved.
            meta = dict(meta, remaining_rejected=meta["rejected"],
                        initial_uncovered=meta["uncovered_lines"], initial_accepted=meta["accepted"])
        submitted = form_text(job)
        result = pair(submitted, labels, data["requirements"],meta)
        if any(not c["valid_span"] for c in result["checks"]):
            return info,None
        info.update(status="PARTIAL" if meta["status"]=="PARTIAL_EXTRACTION" else "COMPLETED",
                    metrics=result["metrics"],elapsed_ms=meta["elapsed_ms"],
                    requests=meta["requests"],usage=meta["usage"])
        result.update(evaluator=VERSION,fixture_sha256=sha256(submitted.encode()).hexdigest(),
                      coordinates="multipart CRLF, global Unicode code points, end exclusive")
        return info,result
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):
        return info,None


def replay(root=OUT, old=OLD):
    summary = dict(evaluator=VERSION)
    for label,folder in (("historical",old),("current",root/"live")):
        historical = label=="historical"
        states = {"scaling":{"status":"NOT_REQUESTED"}}
        for name,expected in identities().items():
            info,report = inspect_file(folder/(name+".json"),name,expected,historical)
            if not historical and info["status"] == "PENDING_AUTHORIZATION":
                permission = "resume" if name=="resume" else "job"
                failure = root/"reports"/f"live-{permission}-browser.json"
                if failure.exists():
                    try:
                        detail = json.loads(failure.read_bytes())["msedge"]
                        if detail.get("identity",{}).get(name)!=expected:
                            info["status"]=INVALID
                        elif detail["status"]=="failed" and detail["stage"]==name:
                            info["status"]="FAILED"
                    except (ValueError,KeyError,TypeError,AttributeError):
                        info["status"]=INVALID
            states[{"devops":"long","resume":"rag"}.get(name,name)] = info
            if report:
                write(root/"evaluator-replay"/(label+"-"+name+".json"),report)
        summary[label] = states
    for name in ("local","controlled"):
        path=root/"reports"/(name+"-browser.json")
        if path.exists():
            matrix=json.loads(path.read_bytes())
            summary[name] = "COMPLETED" if matrix and all(r.get("status")=="passed"
                for r in matrix.values()) else "INCOMPLETE"
    matrix_path = root/"reports/controlled-browser.json"
    if matrix_path.exists():
        detail = json.loads(matrix_path.read_bytes()).get("msedge",{})
        if "recovery" in detail:
            write(root/"diagnostics/recovery.json",detail["recovery"])
    verification = root/"reports/verification.json"
    if verification.exists():
        summary["verification"] = json.loads(verification.read_bytes())
    write(root/"live/status.json",summary)
    write(root/"reports/summary.json",summary)
    return summary


def evaluate(dataset, path, mode):
    reports = {}
    for name,(job,labels) in dataset:
        try:
            items,meta = extract_job(job,mode,Scripted(labels))
            report = pair(job,labels,[asdict(r) for r in items],asdict(meta))
        except ExtractionError as exc:
            report = pair(job,labels,[],dict(status="FAILED",diagnostics=getattr(exc,"diagnostics",[])))
        reports[name]=report
    complete = [r for r in reports.values() if not r["counts"]["failed"] and not r["counts"]["partial"]]
    output = dict(evaluator=VERSION,mode="scripted" if mode=="dynamic" else "curated",
                  overall=aggregate(reports.values()),conditional=aggregate(complete),documents=reports)
    write(path,output)
    print(path,output["overall"]["metrics"]["strict"])


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--report-only",action="store_true")
    parser.add_argument("--holdout",action="store_true")
    args=parser.parse_args()
    replay()
    if not args.report_only:
        for mode in ("dynamic","curated"):
            filename="scripted.json" if mode=="dynamic" else "curated.json"
            if args.holdout:
                from .holdout74 import samples
                evaluate(samples(),OUT/"holdout"/filename,mode)
            else:
                for split in ("development","holdout"):
                    evaluate(((k,v) for s,k,v in cases() if s==split),
                             OUT/"development"/split/filename,mode)
