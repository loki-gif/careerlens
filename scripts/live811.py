"""Opt-in synthetic jobs only. No arbitrary path, resume or recommendation input."""
import argparse
import os
from time import perf_counter, sleep, time

from src.dynamic_requirement_extraction import source_lines, validate
from src.extraction_plan import Budget, code_for
from src.local_requirement_extraction import eligible, validate_enrichment
from src.provider import ExtractionError, Groq
from src.schemas import Extraction
from .evaluate811 import (MODEL, OUT, cases, compare, digest, extract_job, freeze, identity,
                          measure, read, save, total)

PIN = "2d942011eb517fda82020399d44f0a1aabd7b20b6859adb8298ae8823014e0bc"
ROOT = OUT/"live"


class Ledger:
    """Persist reservations before transport. Never replay an interrupted call automatically."""
    def __init__(self, path, limit, stamp):
        self.path = path
        self.limit = limit
        self.data = read(path) if path.exists() else dict(identity=stamp, used=0, last=0, pending=None)
        if self.data["identity"] != stamp:
            raise ValueError("Live checkpoint identity changed")

    def reserve(self, key):
        if self.data["used"] >= self.limit:
            raise ExtractionError("Global request cap")
        sleep(max(0,self.data["last"]+10-time()))
        self.data.update(used=self.data["used"]+1,last=time(),pending=key)
        save(self.path,self.data)

    def finish(self):
        self.data["pending"]=None
        save(self.path,self.data)


class TracedGroq(Groq):
    def __init__(self, ledger, key, allowed):
        super().__init__()
        self.ledger,self.key,self.allowed=ledger,key,allowed
        self.trace=[]
        self.proposals=[]
        self.provider_ms=0

    def _complete(self, lines, prompt, schema, name, timeout):
        if (name!="job" or self.model!=MODEL or self.policy.max_retries or
                not lines or len(lines)>10 or sum(map(len,lines.values()))>900 or
                any(i not in self.allowed or s!=self.allowed[i].text for i,s in lines.items())):
            raise ExtractionError("Synthetic payload rejected")
        self.ledger.reserve(self.key)
        start=perf_counter()
        self.trace.append(dict(lines=lines,prompt_hash=digest(prompt)))
        try:
            payload=super()._complete(lines,prompt,schema,name,timeout)
        finally:
            self.provider_ms+=(perf_counter()-start)*1000
        rows=payload.get("requirements") if isinstance(payload,dict) else None
        for row in rows[:30] if isinstance(rows,list) else []:
            # Never persist arbitrary generated text or HTTP responses.
            try:
                check=validate_enrichment if self.enrichment_mode else validate
                item=check(row,{i:self.allowed[i] for i in lines})
                self.proposals.append(dict(line=row["line"],skills=list(item.skills),
                                           category=item.category,relationship=item.relationship))
            except (ValueError,TypeError,KeyError) as exc:
                # Keep only reviewed validator labels. Provider strings stay outside traces.
                reason=str(exc)
                allowed={"fields","source","enum","priority","terms","arity","ungrounded term",
                         "expected single technology","unexpected qualification","duration",
                         "invalid enrichment constraints","unsupported level","expected exact technology name",
                         "proficiency","illustrative example","unsupported relationship"}
                self.proposals.append(dict(rejection=reason if reason in allowed else "validation"))
        return payload


def run_case(case, mode, ledger, key):
    job=case[2]
    rows, local=extract_job(job,"local")
    baseline=measure(case,rows,local,local.elapsed_ms)
    allowed=({s.line:s.source for s in local.local.statements if eligible(s)}
             if mode=="hybrid" else dict(source_lines(job)))
    provider=TracedGroq(ledger,key,allowed)
    provider.enrichment_mode=mode=="hybrid"
    limits=Budget(chars=900,units=10,chunks=3,requests=min(3,ledger.limit-ledger.data["used"]),
                  retries=0,wait=0,seconds=45,rows=30,corrections=0,output_tokens=1024)
    start=perf_counter()
    try:
        items,meta=extract_job(job,mode,provider,allow_external_job=True,budget=limits)
    except ExtractionError as error:
        items=[]
        meta=Extraction(mode,method=mode,status="FAILED",requests=len(provider.trace),
                        usage=getattr(provider,"usage",{}),warnings=[code_for(error)],
                        diagnostics=getattr(error,"diagnostics",[]))
    elapsed=(perf_counter()-start)*1000
    report=measure(case,items,meta,elapsed)
    used=set()
    for proposal in provider.proposals:
        if "rejection" in proposal:
            continue
        match=next((i for i,r in enumerate(items) if i not in used and
                    list(r.skills)==proposal["skills"] and r.category==proposal["category"]
                    and provider.allowed[proposal["line"]] in r.sources),None)
        if match is None:
            proposal["rejection"]="duplicate or reconciliation conflict"
        else:
            used.add(match)
            proposal["accepted"]=items[match].id
    unmatched=[d for d in report["decisions"] if d["prediction"] and
               d["prediction"]["method"]=="llm_enriched" and d["decision"] not in ("strict","canonical")]
    report.update(local=baseline,delta=compare(baseline,report),sent=provider.trace,
                  incorrect_additions=[d["prediction"]["id"] for d in unmatched],
                  proposals=provider.proposals,provider_ms=provider.provider_ms,
                  reconciliation_ms=getattr(meta.local,"reconciliation_ms",None))
    return report


def summarize(reports):
    base=total([r["local"] for r in reports])
    current=total(reports)
    proposals=[p for r in reports for p in r["proposals"]]
    accepted=sum("accepted" in p for p in proposals)
    missing=sum(len(r["delta"]["lost"]) for r in reports)
    count=sum(r["delta"]["local"] for r in reports)
    delta={k:sum(r["delta"][k] for r in reports) for k in ("tp","fp","fn")}
    for k in ("precision","recall","f1"):
        a,b=(x["metrics"]["canonical"][k] for x in (base,current))
        delta[k]=b-a if None not in (a,b) else None
    invalid=sum("rejection" in p and p["rejection"]!="duplicate or reconciliation conflict"
                for p in proposals)
    return dict(local=base,result=current,delta=delta,preservation=1-missing/count if count else None,
                acceptance=accepted/len(proposals) if proposals else None,
                rejected=len(proposals)-accepted,accepted=accepted,
                validation_rejections=invalid,
                failures=sum(r["extraction"]["fallback"] or r["counts"]["failed"] for r in reports))


def execute(mode, smoke, limit):
    dataset=freeze()
    stamp=dict(dataset=dataset,**identity())
    if dataset!=PIN or read(OUT/"current/identity.json")!=stamp:
        raise ValueError("Run current offline evaluation against the frozen suite first")
    ledger=Ledger(ROOT/"ledger.json",limit,stamp)
    save(ledger.path,ledger.data)
    folder=ROOT/mode
    pending=ledger.data["pending"]
    if pending:
        if not (ROOT/pending).is_file():
            raise RuntimeError("Interrupted transport. Inspect reservation before continuing.")
        ledger.finish()
    if not os.getenv("GROQ_API_KEY","").strip() or Groq().model!=MODEL:
        save(ROOT/"availability.json",dict(status="pending configuration",requests=ledger.data["used"],
             expected=MODEL,identity=stamp))
        print("Pending Groq credentials or expected model configuration")
        return
    save(ROOT/"availability.json",dict(status="configured",expected=MODEL,identity=stamp))
    data=list(cases())
    for i in [2] if smoke else [2]+[j for j in range(len(data)) if j!=2]:
        key=f"{mode}/{i:02}.json"
        path=ROOT/key
        resumed=path.exists()
        if resumed:
            report=read(path)
        else:
            if ledger.data["used"]>=limit:
                print("Request budget exhausted")
                break
            report=run_case(data[i],mode,ledger,key)
            save(path,report)
            ledger.finish()
        if (report["counts"]["failed"] or report["counts"]["partial"] or
                report["extraction"]["fallback"] or report["counts"]["invalid_spans"] or
                (mode=="hybrid" and report["delta"]["lost"])):
            print("Review failed or partial case",i)
            if i==2 or (report["delta"]["lost"] and mode=="hybrid"):
                break
            if not resumed:
                break
    reports=[read(path) for path in sorted(folder.glob("[0-9][0-9].json"))]
    for split in ("development","holdout","all"):
        subset=[r for r in reports if split=="all" or r["split"]==split]
        if subset:
            save(ROOT/f"{mode}-{split}.json",summarize(subset))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--permission",choices=["synthetic-jobs"],required=True)
    parser.add_argument("--mode",choices=["hybrid","dynamic"],required=True)
    parser.add_argument("--budget",type=int,choices=range(1,33),default=1)
    parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args()
    if os.getenv("CAREERLENS_LIVE")!="1":
        parser.error("Explicit live enablement required")
    ROOT.mkdir(parents=True,exist_ok=True)
    lock=ROOT/"writer.lock"
    lock.touch(exist_ok=False)
    try:
        execute(args.mode,args.smoke,args.budget)
    finally:
        lock.unlink()


if __name__=="__main__":
    main()
