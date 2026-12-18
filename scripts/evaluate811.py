"""Offline paired evaluation. The extractor receives only the synthetic job string."""
import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter

from src.extraction import extract_job
from src.provider import PROMPT, PROMPT_VERSION
from src.taxonomy import load, VERSION
from . import evaluate81, metrics74, phase73_cases

OUT = Path("outputs/phase811")
MODEL = "openai/gpt-oss-20b"


def digest(data):
    return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def hashes(files):
    return {p.as_posix(): sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in files}


def identity():
    files = sorted(Path("src").rglob("*.py"))
    files += [Path("scripts") / name for name in ("evaluate811.py", "live811.py", "metrics74.py",
              "grounding.py", "evaluate81.py", "phase73_cases.py") if (Path("scripts") / name).exists()]
    return dict(code=hashes(files), model=MODEL, prompt=PROMPT_VERSION, prompt_hash=digest(PROMPT),
                enrichment="v1", taxonomy_version=VERSION, taxonomy_hash=load().fingerprint)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf8")
    tmp.replace(path)


def read(path):
    return json.loads(path.read_bytes())


def cases():
    for _, name, (job, gold) in list(phase73_cases.cases())[:2]:
        yield "development", name, job, gold, []
    for split, file in (("development","dev811_"), ("holdout","blind811_")):
        for _, name, job, gold, unknown in evaluate81.annotated(file):
            yield split, name, job, gold, unknown


def freeze(create=False):
    data = [dict(split=s, name=n, job=j, unknown=u, labels=[
        dict(g, source=t, start=j.index(t), end=j.index(t)+len(t)) for t,g in labels.items()])
        for s,n,j,labels,u in cases()]
    rules = hashes([Path("scripts") / f for f in ("metrics74.py","grounding.py","evaluate811.py")])
    record = dict(data=data, rules=rules, fingerprint=digest([data,rules]))
    path = OUT/"datasets/frozen.json"
    if create and not path.exists():
        save(path,record)
    if read(path) != record:
        raise ValueError("Frozen fixtures or metrics changed")
    return record["fingerprint"]


def measure(case, items, meta, elapsed):
    split, name, job, labels, unknown = case
    rows = list(map(asdict, items))
    result = metrics74.pair(job,labels,rows,asdict(meta))
    c = Counter(result["counts"])
    def add(key, success):
        c[key+"_n"] += 1
        c[key] += int(bool(success))
    for d in result["decisions"]:
        g, r = d["gold"], d["prediction"]
        if not g:
            continue
        hit = d["decision"] in ("strict","canonical")
        if g["priority"]=="REQUIRED":
            add("mandatory",hit and r["priority"]=="REQUIRED")
        if g["relationship"]!="SINGLE":
            add(g["relationship"],hit)
        if g["category"] in ("EDUCATION","CERTIFICATION","RESPONSIBILITY","EXPERIENCE"):
            add(g["category"],hit and r["category"]==g["category"])
        if set(g["skills"]).intersection(unknown):
            add("unknown_recovery",hit)
        add("abstention",not hit and not any(s["text"]==g["source_text"]
                                              for row in rows for s in row["sources"]))
    c.update(ms=elapsed, input_tokens=meta.usage.get("prompt_tokens",0),
             output_tokens=meta.usage.get("completion_tokens",0))
    for diag in meta.diagnostics:
        c["rate_limits"] += int(diag.get("http")==429)
        c["timeouts"] += int(diag.get("code")=="PROVIDER_TIMEOUT")
    result.update(split=split,name=name,rows=rows,counts=dict(c),metrics=metrics74.metrics(c))
    return result


def compare(base, other):
    before, after = base["counts"], other["counts"]
    tp = after["canonical"]-before["canonical"]
    lost = [r["id"] for r in base["rows"] if r not in other["rows"]]
    return dict(tp=tp, fp=after["returned"]-before["returned"]-tp, fn=-tp,
                lost=lost, local=len(base["rows"]), **{
        k:None if None in (v,other["metrics"]["canonical"][k]) else other["metrics"]["canonical"][k]-v
        for k,v in base["metrics"]["canonical"].items()})


def total(reports):
    out = metrics74.aggregate(reports)
    times = sorted(r["counts"]["ms"] for r in reports)
    out.update(median_ms=median(times),p95_ms=times[ceil(.95*len(times))-1] if len(times)>=20 else None)
    return out


def offline(folder):
    target = OUT/folder
    stamp = dict(dataset=freeze(), **identity())
    if (target/"identity.json").exists() and read(target/"identity.json")!=stamp:
        raise ValueError("Refusing to overwrite a different evaluation")
    save(target/"identity.json",stamp)
    for split in ("development","holdout"):
        results = {}
        for mode in ("curated","local","hybrid"):
            reports = []
            for case in cases():
                if case[0]!=split:
                    continue
                start = perf_counter()
                items, meta = extract_job(case[2],mode)
                assert not meta.requests
                result = measure(case,items,meta,(perf_counter()-start)*1000)
                if mode=="hybrid":
                    result["delta"]=compare(results["local"][len(reports)],result)
                reports.append(result)
            results[mode]=reports
            save(target/split/(mode+".json"),reports)
        summary={k:total(v) for k,v in results.items()}
        save(target/split/"summary.json",summary)
        if folder!="baseline":
            print(split,summary["local"]["metrics"]["canonical"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["freeze","baseline","current"])
    action=parser.parse_args().action
    if action=="freeze":
        print(freeze(True))
    else:
        offline(action)
