"""Summarize archived comparisons and reproduce historical scores in an isolated tree."""
from hashlib import sha256
from pathlib import Path
import re
from xml.etree import ElementTree

from src.taxonomy import load, norm

from . import evaluate81
from .evaluate811 import OUT, read, save, freeze, identity
from .live811 import summarize


def verify_archive():
    archive=read(OUT/"baseline/archive.json")
    if any(sha256(Path(name).read_bytes()).hexdigest()!=value for name,value in archive.items()):
        raise ValueError("Historical outputs changed")
    return len(archive)


def audit_local(reports):
    index=load()
    flags=[]
    for report in reports:
        for check,row in zip(report["checks"],report["rows"],strict=True):
            if check["supported"]:
                continue
            # Diagnostic only. Preserve historical lexical scores unchanged.
            matched=all(all(index.names.get(norm(skill)) in
                        [c for _,c in index.find(source["text"])] for skill in row["skills"])
                        for source in row["sources"])
            flags.append(dict(name=report["name"],id=row["id"],members=row["skills"],
                              member_alias_coverage=matched))
    return flags


def verification():
    result={}
    root=OUT/"reports"
    for label in ("python","model"):
        path=root/(label+".xml")
        if path.is_file():
            suite=ElementTree.parse(path).find("testsuite")
            result[label]={k:int(suite.get(k)) for k in ("tests","skipped","failures","errors")}
    if (root/"frontend.json").is_file():
        run=read(root/"frontend.json")
        result["frontend"]={k:v for k,v in run.items() if k.startswith("num") and k.endswith("Tests")}
    if (root/"nlp-browser.json").is_file():
        result["browser"]=read(root/"nlp-browser.json")
    patterns=re.compile(rb"gsk_[a-z0-9]{24,}|Bearer\s+[a-z0-9_.-]{20,}|BEGIN .*PRIVATE KEY|"
                        rb"synthetic-secret-marker|synthetic private marker",re.I)
    scanned=0
    for path in OUT.rglob("*"):
        if path.suffix in (".json",".jsonl",".log",".xml",".txt") and path.is_file():
            scanned+=1
            if patterns.search(path.read_bytes().replace(b"\x00",b"")):
                raise ValueError("Review possible private marker in "+path.name)
    result["text_artifacts_scanned"]=scanned
    return result


def main():
    dataset=freeze()
    if read(OUT/"current/identity.json")!=dict(dataset=dataset,**identity()):
        raise ValueError("Current extractor identity mismatch")
    result={}
    pooled=[]
    for split in ("development","holdout"):
        baseline=read(OUT/"baseline"/split/"local.json")
        current=read(OUT/"current"/split/"local.json")
        offline=read(OUT/"current"/split/"hybrid.json")
        assert [r["name"] for r in baseline]==[r["name"] for r in current]
        assert all(r["rows"]==s["rows"] for r,s in zip(offline,current,strict=True))
        result[split]={name:read(OUT/name/split/"summary.json") for name in ("baseline","current")}
        pooled.extend(current)
        result[split]["lexical_flags"]=audit_local(current)
        flags=[]
        for before,after in zip(baseline,current,strict=True):
            errors=[d for d in after["decisions"] if d["decision"]!="strict" or d["differences"]]
            flags.append(dict(name=after["name"],before=before["metrics"],after=after["metrics"],
                              errors=errors,review=[s for s in after["extraction"]["local"]["statements"]
                                                 if s["decision"]=="review"]))
        save(OUT/"diagnostics"/(split+".json"),flags)
    for name,rows in (("development",evaluate81.development()),("holdout",evaluate81.annotated("holdout"))):
        reports=[evaluate81.assess(case,"local") for case in rows]
        assert not any(r["counts"]["failed"] for r in reports)
        summary=evaluate81.summary(reports)
        save(OUT/"comparisons"/("historical-"+name+".json"),dict(summary=summary,reports=reports))
        print("Historical",name,summary["metrics"]["canonical"])
    from .evaluate811 import total
    save(OUT/"performance/local.json",total(pooled))
    result["verification"]=verification()
    result["archive_verified"]=verify_archive() if (OUT/"baseline/archive.json").exists() else None
    for mode in ("hybrid","dynamic"):
        paths=sorted((OUT/"live"/mode).glob("[0-9][0-9].json"))
        result["live_"+mode]=summarize([read(p) for p in paths]) if paths else "pending"
    save(OUT/"comparisons/summary.json",result)


if __name__=="__main__":
    main()
