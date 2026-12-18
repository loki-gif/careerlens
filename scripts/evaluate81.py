"""Synthetic only. Freeze inputs before holdout. No provider in default or replay mode."""
import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean, median
from time import perf_counter

from src.evaluate import PRIORITY, CATEGORY
from src.extraction import extract_job
from src.local_requirement_extraction import extract_local
from src.schemas import Extraction
from src.taxonomy import load, norm
from . import metrics74, phase73_cases, holdout74

OUT=Path("outputs/phase81")
LAYERS=("curated","lookup","context","relationship","local","hybrid")


class Labels(list):
    def items(self):
        return iter(self)


def label(spec):
    priority,category,description=spec.split(" ",2)
    terms,duration,level=(description.split("/")+["",""])[:3]
    skills=re.split(r"[|&]",terms)
    return dict(priority=PRIORITY[priority],category=({**CATEGORY,"O":"OTHER"})[category],
                relationship="ANY_OF" if "|" in terms else "ALL_OF" if "&" in terms else "SINGLE",
                skills=skills,duration=duration or None,proficiency=level or None)


def annotated(name):
    for block in re.split(r"(?m)^# ",Path("scripts/"+name+"81.txt").read_text(encoding="utf8"))[1:]:
        title,*lines=block.strip().splitlines()
        gold=Labels()
        job=[]
        unknown=[]
        for line in lines:
            if line.startswith("@"):
                job.append(line[1:])
                continue
            spec,source=line.split(" :: ")
            job.append(source)
            for item in spec.split(";"):
                if item.startswith("? "):
                    unknown.append(item[2:])
                else:
                    gold.append((source,label(item)))
        yield name,title,"\n".join(job),gold,unknown


def development():
    for file in ("jobs","holdout"):
        for name,job,*rows in json.loads(Path("tests/"+file+".json").read_bytes()):
            gold=Labels()
            for skills,p,c,line,*extra in rows:
                attrs=extra[-1] if extra and isinstance(extra[-1],dict) else {}
                gold.append((job.splitlines()[line-1],dict(label(f"{p} {c} {skills}"),**attrs)))
            yield file,name,job,gold,[]
    for split,name,(job,gold) in phase73_cases.cases():
        yield "phase73_"+split,name,job,gold,[]
    for name,(job,gold) in holdout74.samples():
        yield "phase74",name,job,gold,[]
    yield from annotated("development")


def frozen(dataset):
    files=[Path(__file__),Path("scripts/metrics74.py"),Path("scripts/grounding.py"),
           Path("scripts/holdout81.txt"),*sorted(Path("src").rglob("*.py"))]
    material=[]
    for _,name,job,gold,unknown in dataset:
        material.append(dict(title=name,job=job,unknown=unknown,
            groups=[dict(g,start=job.index(s),end=job.index(s)+len(s),source=s) for s,g in gold]))
    return dict(data=material,digest=sha256(json.dumps(material,sort_keys=True).encode()).hexdigest(),
        taxonomy=load().fingerprint,files={p.resolve().relative_to(Path.cwd()).as_posix():sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                           for p in files})


def assess(case,mode):
    split,title,job,gold,unknown=case
    start=perf_counter()
    try:
        if mode in ("lookup","context","relationship"):
            meta=Extraction("local")
            rows=extract_local(job,meta,layer=mode)
        else:
            rows,meta=extract_job(job,mode)
    except Exception as exc:
        rows=[]
        meta=Extraction(mode,status="FAILED",warnings=[type(exc).__name__])
    elapsed=(perf_counter()-start)*1000
    assert not meta.requests
    predictions=list(map(asdict,rows))
    report=metrics74.pair(job,gold,predictions,asdict(meta))
    c=Counter(report["counts"])
    c["ms"]=elapsed
    def check(name,passed):
        c[name+"_n"]+=1
        c[name]+=int(bool(passed))
    def members(items):
        return Counter(t for r in items for t in metrics74.key(r,True)[0])
    expected=members(g for _,g in gold.items())
    returned=members(predictions)
    c["member_tp"]=sum((expected & returned).values())
    c["member_gold"]=sum(expected.values())
    c["member_predictions"]=sum(returned.values())
    statements=meta.local.statements if meta.local else []
    for word in unknown:
        check("unknown_review",any(word in s.unknown and s.decision=="review" for s in statements))
    c["deferrals"]=meta.deferrals
    c["input_tokens"]=meta.usage.get("prompt_tokens",0)
    c["output_tokens"]=meta.usage.get("completion_tokens",0)
    for s in statements:
        check("ambiguity_rate",any(x.ambiguous for x in s.mentions))
        check("review_rate",s.decision=="review")
        c["unknown_candidates"]+=len(s.unknown)

    index=load()
    for r in predictions:
        for term in r["skills"]:
            concept=index.names.get(norm(term))
            if concept and concept.ambiguous:
                check("ambiguous_extra",not any(term.lower() in [x.lower() for x in g["skills"]]
                      and any(s["text"]==source for s in r["sources"]) for source,g in gold.items()))
    for d in report["decisions"]:
        g,r=d["gold"],d["prediction"]
        if not g:
            continue
        hit=d["decision"] in ("strict","canonical")
        if g["relationship"]!="SINGLE":
            check(g["relationship"],hit)
        if g["category"] in ("EDUCATION","CERTIFICATION","RESPONSIBILITY","EXPERIENCE"):
            check(g["category"],hit and r["category"]==g["category"])
        for m,concept in index.find(g["source_text"]):
            if m[0].lower()!=concept.label.lower() and concept.label.lower() in map(str.lower,g["skills"]):
                check("alias",r and concept.label.lower() in map(str.lower,r["skills"]))
    report.update(title=title,split=split,job=job,counts=dict(c),metrics=metrics74.metrics(c))
    return report


def summary(reports):
    out=metrics74.aggregate(reports)
    c=out["counts"]
    t,n,m=c["member_tp"],c["member_predictions"],c["member_gold"]
    out.update(member=[t/n if n else None,t/m if m else None,2*t/(n+m) if n+m else None],
               median_ms=median(r["counts"]["ms"] for r in reports),
               macro_f1=mean(r["metrics"]["canonical"]["f1"] or 0 for r in reports),
               errors=dict(sum((Counter(r["strict_miss_reasons"]) for r in reports),Counter())),
               differences=dict(Counter(x for r in reports for d in r["decisions"] for x in d.get("differences",[]))))
    complete=[r for r in reports if not r["counts"]["failed"] and not r["counts"]["partial"]]
    out["conditional"]=metrics74.aggregate(complete)["metrics"] if complete else None
    return out


def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2),encoding="utf8")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("suite",choices=["development","holdout","freeze"])
    parser.add_argument("--report-only",action="store_true")
    args=parser.parse_args()
    target=OUT/args.suite
    if args.suite!="development":
        data=list(annotated("holdout"))
        path=OUT/"holdout/freeze.json"
        value=frozen(data)
        if not path.exists() and args.suite=="freeze":
            save(path,value)
        if json.loads(path.read_bytes())!=value:
            raise ValueError("Frozen inputs changed")
        print(value["digest"])
        if args.suite=="freeze":
            return
    else:
        data=list(development())
    for mode in LAYERS:
        path=target/(mode+".json")
        if not args.report_only:
            save(path,[assess(case,mode) for case in data])
        reports=json.loads(path.read_bytes())
        result={"overall":summary(reports)}
        for split in sorted({r["split"] for r in reports}):
            result[split]=summary([r for r in reports if r["split"]==split])
        save(OUT/"ablation"/(args.suite+"-"+mode+".json"),result)
        a=result["overall"]
        print(mode,len(reports),a["metrics"]["canonical"],a["counts"]["failed"])
        if mode=="local":
            for r in reports:
                if r["title"] in ("devops","short"):
                    print(r["title"],r["metrics"]["canonical"],r["counts"]["unsupported"])


if __name__=="__main__":
    main()
