"""Evaluate synthetic line replay separately from curated and authorized live exports."""
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from src.extraction import extract_job
from src.provider import ExtractionError
from .phase73_cases import Scripted, cases

ROOT=Path("outputs/phase73/extraction")


def compare(job, labels, requirements):
    def key(row):
        return tuple(sorted(t.lower() for t in row["skills"])),row["relationship"]
    gold={key(v):v for v in labels.values()}
    predicted={key(v):v for v in requirements}
    common=gold.keys() & predicted.keys()
    count=Counter(expected=len(gold),returned=len(requirements),correct=len(common),
                  duplicates=len(requirements)-len(predicted),unmatched=len(predicted.keys()-gold.keys()))
    for item in requirements:
        grounded = bool(item["sources"]) and all(job[s["start"]:s["end"]]==s["text"] for s in item["sources"])
        count["grounded"] += grounded
        count["unsupported"] += not grounded
    for k,v in gold.items():
        actual=predicted.get(k,{})
        for prop in ("priority","category","duration","proficiency"):
            if v[prop] is None or (prop in ("priority","category") and k not in common):
                continue
            name=v[prop] if prop=="priority" else prop
            count[name+"_n"]+=1
            count[name]+=actual.get(prop)==v[prop]
        for label,applies in [(v["relationship"],True),("eligibility",v["category"] in ("EDUCATION","EXPERIENCE")),
                              ("example",any(key(g)==k and ("such as" in s or "e.g." in s) for s,g in labels.items()))]:
            if applies:
                count[label+"_n"]+=1
                count[label]+=bool(actual) and (label!="eligibility" or (actual["category"]==v["category"] and actual["duration"]==v["duration"]))
    return count


def summary(rows):
    totals=Counter()
    for r in rows:
        totals.update(r["counts"])
    def ratio(x,y):
        return x/y if y else None
    n=totals["correct"]
    metrics=dict(precision=ratio(n,totals["returned"]),recall=ratio(n,totals["expected"]),
                 f1=ratio(2*n,totals["returned"]+totals["expected"]))
    for key in ("grounded","duplicates","unsupported"):
        metrics[key]=ratio(totals[key],totals["returned"])
    for key in list(totals):
        if key.endswith("_n"):
            metrics[key[:-2]]=ratio(totals[key[:-2]],totals[key])
    for status in ("failed","partial","processed"):
        metrics[status]=ratio(sum(r["status"]==status for r in rows),len(rows))
    return dict(jobs=len(rows),metrics=metrics,counts=totals)


def run():
    for mode in ("controlled","curated"):
        rows=[]
        for split,name,(job,labels) in cases():
            try:
                items,info=extract_job(job,"dynamic" if mode=="controlled" else mode,Scripted(labels))
                state="partial" if info.status=="PARTIAL_EXTRACTION" else "processed"
                detail=asdict(info)
            except ExtractionError:
                items,state,detail=[],"failed",{}
            rows.append(dict(name=name,split=split,length=len(job),status=state,details=detail,
                             counts=compare(job,labels,[asdict(i) for i in items])))
        for split in ("development","holdout"):
            subset=[r for r in rows if r["split"]==split]
            result=dict(all_jobs=summary(subset),conditional=summary([r for r in subset if r["status"]=="processed"]),
                        documents=subset)
            result["bands"]={str(size):summary([r for r in subset if abs(r["length"]-size)<180]) for size in (200,1000,2500,4500,8000,15000)}
            folder=ROOT/split
            folder.mkdir(parents=True,exist_ok=True)
            (folder/(mode+".json")).write_text(json.dumps(result,indent=2))
            print(mode,split,result["all_jobs"]["metrics"])


if __name__=="__main__":
    run()
