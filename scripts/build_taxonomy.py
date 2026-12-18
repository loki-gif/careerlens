"""Compile the reviewed English vocabulary against a pinned official distribution."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import json

from src.taxonomy import ROOT, VERSION, Concept, stable, validate, load

URL="https://www.onetcenter.org/dl_files/database/db_31_1_csv/software_skills.csv"
PIN="74d3f02019cac94044b066a70c04acad15e051d8921516d78f63f5c4124d393a"


def category(domain,label):
    known={"credentials":"CERTIFICATION","education":"EDUCATION","people":"SOFT_SKILL",
           "web":"TECHNICAL_SKILL","languages":"TECHNICAL_SKILL","network":"TECHNICAL_SKILL"}
    if label in ("TensorFlow","PyTorch","NumPy","pandas","DAX","SQLAlchemy","JAX",
                 "scikit-learn","CI","CI/CD","ETL","EDA","Flutter","unit testing","test automation"):
        return "TECHNICAL_SKILL"
    if label in ("cartography","information security","machine learning","cloud computing","networking"):
        return "DOMAIN_KNOWLEDGE"
    return known.get(domain,"TOOL_OR_PLATFORM")


def build(path,root=ROOT):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Unexpected O*NET release. Review before changing the pin.")
    external=defaultdict(set)
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not {"O*NET-SOC Code","Element ID","Workplace Example"}<=set(reader.fieldnames):
            raise ValueError("Invalid source columns")
        for r in reader:
            external[r["Workplace Example"].casefold()].add(r["Element ID"])
    source=(root/"technology_supplement.json").read_bytes().replace(b"\r\n",b"\n")
    spec=json.loads(source)
    if spec["version"]!=VERSION:
        raise ValueError("Wrong supplement")
    parents={k:stable(p) for p,children in spec["parents"].items() for k in children}
    surfaces=[item.split("=") for entries in spec["domains"].values() for item in entries]
    if (not set(parents)<={s[0] for s in surfaces}
            or len(parents)!=sum(map(len,spec["parents"].values()))
            or not set(spec["ambiguous"])<={name for s in surfaces for name in s}):
        raise ValueError("Unknown or conflicting parent or ambiguity rule")
    rows=[]
    for domain,entries in spec["domains"].items():
        for entry in entries:
            label,*aliases=entry.split("=")
            ids=tuple(sorted(external.get(label.casefold(),())))
            ambiguous=tuple(n for n in (label,*aliases) if n in spec["ambiguous"])
            rows.append(Concept(stable(label),label,tuple(aliases),category(domain,label),domain,
                                parents.get(label),ambiguous,"onet-31.1" if ids else "supplement-1.0.0",ids))
    rows.sort(key=lambda c:c.id)
    names=validate(rows)
    payload=(json.dumps([asdict(c) for c in rows],sort_keys=True,separators=(",",":"))+"\n").encode()
    manifest=dict(version=VERSION,source_url=URL,source_sha256=PIN,source_bytes=len(raw),
                  supplement_sha256=sha256(source).hexdigest(),license="LICENSES.md",
                  concepts=len(rows),aliases=len(names)-len(rows),ambiguous=sum(len(c.ambiguous) for c in rows),
                  by_domain=Counter(c.domain for c in rows),by_category=Counter(c.category for c in rows),
                  sources=Counter(c.source for c in rows),bytes=len(payload),sha256=sha256(payload).hexdigest())
    (root/"concepts.json").write_bytes(payload)
    (root/"manifest.json").write_bytes((json.dumps(manifest,indent=2,sort_keys=True)+"\n").encode())
    return manifest


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path)
    args=parser.parse_args()
    if args.source:
        build(args.source)
    import tracemalloc
    tracemalloc.start()
    idx=load()
    peak=tracemalloc.get_traced_memory()[1]
    output=Path("outputs/phase81/taxonomy")
    output.mkdir(parents=True,exist_ok=True)
    report=dict(json.loads((ROOT/"manifest.json").read_bytes()),load_ms=idx.load_ms,index_ms=idx.index_ms,
                peak_python_bytes=peak,validated=True)
    (output/"validation.json").write_text(json.dumps(report,indent=2))
    print(report)
