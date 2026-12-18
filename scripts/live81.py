"""Only synthetic job permissions. No resume data, no automatic retries across runs."""
import argparse
from dataclasses import asdict
import os
from time import perf_counter, sleep

from .evaluate81 import development, annotated, frozen, OUT, save
from .metrics74 import pair
from src.extraction import extract_job
from src.extraction_plan import Budget
from src.provider import Groq


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--permission",required=True,choices=["job","holdout-job"])
    args=parser.parse_args()
    if os.getenv("CAREERLENS_LIVE")!="1" or not os.getenv("GROQ_API_KEY"):
        parser.error("Enable live evaluation and supply credentials for this process.")
    if args.permission=="job":
        cases=[c for c in development() if c[1] in ("short","devops")]
    else:
        import json
        data=list(annotated("holdout"))
        if frozen(data)!=json.loads((OUT/"holdout/freeze.json").read_bytes()):
            parser.error("Freeze mismatch")
        cases=[data[3],data[11]]  # fixed before evaluation
    target=OUT/"live"/args.permission
    target.mkdir(parents=True,exist_ok=False)
    for i,(_,name,job,gold,_) in enumerate(cases):
        if i:
            sleep(10)
        start=perf_counter()
        baseline,_=extract_job(job,"local")
        items,meta=extract_job(job,"hybrid",Groq(),allow_external_job=True,
                               budget=Budget(requests=1,retries=0))
        report=pair(job,gold,list(map(asdict,items)),asdict(meta))
        report.update(title=name,elapsed_ms=(perf_counter()-start)*1000,
                      retained=all(any(r.skills==b.skills and r.sources==b.sources and
                                       r.relationship==b.relationship for r in items) for b in baseline))
        save(target/f"{i}.json",report)
        if not report["retained"] or meta.fallback or meta.status=="PARTIAL_EXTRACTION":
            break


if __name__=="__main__":
    main()
