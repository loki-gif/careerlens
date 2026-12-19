"""Offline synthetic replay. Run baseline on the original tree before changing production."""
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import sys
from time import perf_counter
from unittest.mock import patch

from src import taxonomy
from src.analysis_service import analyze_texts
from src.config import AnalysisConfig
from src.evaluate_documents import write_file
from src.extraction import extract_job
from src.extract_text import extract_text
from src.hybrid_matching import hybrid_match
from src.schemas import JobRequirement, Priority, ResumeEvidence
from src.semantic_matching import SemanticMatcher
from src.structured_evidence import extract_structured_evidence
from src.text_cleaning import clean_text
from . import evaluate81, evaluate811, metrics74

ROOT = Path("outputs/phase83")
DATA = Path("scripts/jobs83.txt")
CONFIG = AnalysisConfig(extraction_mode="local", matching_mode="hybrid", scoring=True)
RAW = """Skills
Kafka fundamentals
SQL
Databases: PostgreSQL, MongoDB,
Redis, relational and NoSQL databases
C++, C#, .NET, Node.js, CI/CD, HTTP/HTTPS, TCP/IP
Projects
Event Relay
- Built a Kafka-
compatible Redpanda pipeline for analytics.
- Worked with Docker-based infrastructure, Prometheus,
Grafana and GitHub Actions.
- Developed Python-based event-driven client-server services.
- Implemented prioriti-
zation for analytical workflows.
Experience
Support associate
- Wrote SQL queries to validate records."""
EXPECTED = [
    "Kafka fundamentals", "SQL", "Databases: PostgreSQL, MongoDB, Redis, relational and NoSQL databases",
    "C++, C#, .NET, Node.js, CI/CD, HTTP/HTTPS, TCP/IP",
    "Built a Kafka-compatible Redpanda pipeline for analytics.",
    "Worked with Docker-based infrastructure, Prometheus, Grafana and GitHub Actions.",
    "Developed Python-based event-driven client-server services.",
    "Implemented prioritization for analytical workflows.", "Wrote SQL queries to validate records."]
TOKENS = "Kafka-compatible PostgreSQL C++ C# .NET Node.js CI/CD HTTP/HTTPS TCP/IP GitHub_Actions Python-based event-driven client-server prioritization".replace("_","~").split()
GENERIC = set("data modeling;log analysis;command-line tools;ticketing systems;spreadsheets;office productivity tools;code repositories;network troubleshooting;version control;incident investigation;performance monitoring;stakeholder communication;data transformation;database troubleshooting;debugging;software testing;statistical analysis;technical documentation;shell scripting;cloud platforms;vector databases".split(";"))
# Independent expected retrieval and assessment by evidence index.
PROBES = [
    ("Kafka", ["Built a Kafka-compatible Redpanda pipeline for orders."], {0:"INSUFFICIENT"}),
    ("SQL", ["Built PostgreSQL services for orders."], {0:"INSUFFICIENT"}),
    ("code repositories", ["Managed GitHub repositories for billing."], {0:"INSUFFICIENT"}),
    ("performance monitoring", ["Configured Prometheus alerts for services."], {0:"INSUFFICIENT"}),
    ("SQL", ["Wrote SQL queries to validate records.","Built API services using Java."], {0:"DEMONSTRATED"}),
    ("Postgres", ["Configured PostgreSQL databases for invoices."], {0:"DEMONSTRATED"}),
    ("Kafka", ["Deployed Kafka clusters for orders."], {0:"DEMONSTRATED"}),
    ("Java", ["Built JavaScript apps for stores."], {}),
    ("SQL", ["SQL"], {0:"MENTION_ONLY"}),
    ("Kafka", ["Kafka fundamentals"], {0:"LEARNING_OR_FAMILIARITY"}),
    ("log analysis", ["Configured Grafana dashboards for servers."], {}),
    ("Python", ["Built Python services for invoices."], {0:"DEMONSTRATED"}),
]


def save(path,data):
    path=ROOT/path
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(json.dumps(data,indent=2,sort_keys=True).encode())


def inventory():
    return {p.as_posix():sha256(p.read_bytes()).hexdigest() for p in Path("outputs").rglob("*")
            if p.is_file() and ROOT not in p.parents}


def jobs(split):
    content=DATA.read_text(encoding="utf8").split("=== HOLDOUT ===")[split=="holdout"]
    for block in re.split(r"(?m)^# ",content)[1:]:
        name,*lines=block.strip().splitlines()
        gold=[]
        job=[]
        for line in lines:
            source,_,spec=line.partition(" ~ ")
            job.append(source)
            for group in spec.split(" / ") if spec else []:
                terms,_,level=group[2:].partition(":")
                gold.append((source,group[0],re.split("[&|]",terms),
                             "ANY_OF" if "|" in terms else "ALL_OF" if "&" in terms else "SINGLE",level))
        yield name,"\n".join(job),gold


def timed(stats,key,fn,*args,**kwargs):
    start=perf_counter()
    out=fn(*args,**kwargs)
    stats.setdefault(key,[]).append(1000*(perf_counter()-start))
    return out


def canonical(terms):
    aliases={"it":"information technology","gcp":"google cloud platform","kafka":"apache kafka",
             "cassandra":"apache cassandra","postgres":"postgresql"}
    return sorted(aliases.get(t.casefold(),t.casefold()) for t in terms)


def extraction(split,stats):
    c=Counter()
    details=[]
    for name,job,gold in jobs(split):
        rows,meta=timed(stats,"local",extract_job,job,"local")
        c.update(jobs=1,gold=len(gold),pred=len(rows))
        available=list(rows)
        errors=[]
        for source,p,terms,relation,level in gold:
            match=next((r for r in available if canonical(r.skills)==canonical(terms)
                        and r.source_text in source),None)
            for tag,condition in [("generic",any(t in GENERIC for t in terms)),
                    ("compound",relation=="ALL_OF"),("choice",relation=="ANY_OF"),
                    ("illustrative","such as" in source and relation=="SINGLE"),
                    ("preferred_example","preferably" in source and p=="P"),
                    ("duty",bool(re.match("Prepare |Test |Monitor |Investigate ",source))),
                    ("qualification",bool(level))]:
                if condition:
                    c[tag+"_n"]+=1
                    c[tag]+=int(bool(match and match.relationship==relation and
                        (tag!="preferred_example" or match.priority.value.startswith("P")) and
                        (tag!="qualification" or level.casefold() in
                         [(match.duration or "").casefold(),(match.proficiency or "").casefold()])))
            if not match:
                errors.append(["miss",terms])
                continue
            available.remove(match)
            priority=match.priority.value.startswith(p)
            logic=match.relationship==relation
            c.update(hit=1,priority=int(priority),logic=int(logic),
                     strict=int(priority and logic and list(match.skills)==terms and
                        (match.duration or match.proficiency or "").casefold()==level.casefold()))
            if not (priority and logic):
                errors.append(["attributes",terms])
        lines=[s for s in job.splitlines() if not any(g[0]==s for g in gold)]
        c.update(negative=len(lines),false_lines=sum(any(r.source_text in s for r in rows) for s in lines),
                 duplicates=len(rows)-len({(r.skills,r.relationship,r.duration,r.proficiency) for r in rows}),
                 spans=sum(len(r.sources) for r in rows),valid=sum(job[s.start:s.end]==s.text and bool(s.text)
                 for r in rows for s in r.sources),candidates=sum(s.decision!="excluded" for s in meta.local.statements),
                 partial=sum(s.reason.startswith("partial") for s in meta.local.statements),
                 exact_scope=int(not errors and not available))
        details.append(dict(name=name,errors=errors,extra=[r.text for r in available],rows=list(map(asdict,rows)),
                            statements=list(map(asdict,meta.local.statements))))
    return dict(counts=c,details=details)


def documents(folder,stats):
    from pypdf import PdfWriter, PdfReader
    directory=ROOT/"documents"
    directory.mkdir(exist_ok=True)
    totals=Counter()
    for name in ["lab.txt","lab.docx","lab.pdf","pages.pdf","positioned.pdf"]:
        path=directory/name
        if not path.exists():
            if name=="pages.pdf":
                writer=PdfWriter()
                for i,part in enumerate(RAW.split("\nProjects\n")):
                    piece=directory/f"page{i}.pdf"
                    write_file(piece,("Projects\n" if i else "")+part)
                    writer.append(str(piece))
                writer.write(str(path))
            elif name=="positioned.pdf":
                reader=PdfReader(directory/"lab.pdf")
                writer=PdfWriter()
                page=writer.add_page(reader.pages[0])
                stream=page.get_contents()
                data=stream.get_data()
                for phrase in ("relational and NoSQL databases","analytical workflows"):
                    before=phrase.encode().hex().encode()
                    data=data.replace(before, b"> Tj [<"+b"> -120 <".join(w.encode().hex().encode() for w in phrase.split())+b">] TJ <")
                stream.set_data(data)
                page.replace_contents(stream)
                writer.write(str(path))
            else:
                write_file(path,RAW)
        raw=timed(stats,path.suffix,extract_text,path)
        clean=timed(stats,"normalize",clean_text,raw)
        evidence=timed(stats,"construct",extract_structured_evidence,clean,include_short=True)
        texts=[e["evidence"] for e in evidence]
        totals.update(tokens=sum(t.replace("~"," ") in clean for t in TOKENS),token_n=len(TOKENS),
                      spaces=sum(t in clean for t in ("relational and NoSQL databases","analytical workflows")),
                      spaces_n=2,expected=len(EXPECTED),returned=len(texts),duplicates=len(texts)-len(set(texts)),
                      complete=sum(t in texts for t in EXPECTED))
        for i,t in enumerate(EXPECTED):
            section="skills" if i<4 else "projects" if i<8 else "experience"
            totals["section"]+=int(any(e["evidence"]==t and e["section"]==section for e in evidence))
            if section=="projects":
                totals["project_n"]+=1
                totals["project"]+=int(any(e["evidence"]==t and e["source_title"]=="Event Relay" for e in evidence))
        save(folder+"/parsing/"+name+".json",dict(raw=raw,clean=clean,evidence=evidence))
    return totals


def probes(stats,folder):
    c=Counter()
    for i,(term,lines,gold) in enumerate(PROBES):
        records=[ResumeEvidence(line,"skills" if len(line.split())<=2 else "projects",None,None) for line in lines]
        req=JobRequirement("R1",term,Priority.REQUIRED,category="TECHNICAL_SKILL")
        row,=timed(stats,"retrieve",hybrid_match,[req],records,CONFIG)
        found=[int(k.evidence_id[1:])-1 for k in row.members[0].candidates]
        hits=set(gold).intersection(found)
        c.update(queries=1,relevant=len(gold),returned=len(found),hits=len(hits),
                 unsupported=len(found)-len(hits),covered=int(bool(hits)),positive=int(bool(gold)),
                 rr=next((1/(j+1) for j,k in enumerate(found) if k in gold),0))
        for k,q in gold.items():
            c[q+"_n"]+=1
            c[q]+=int(k in hits)
            if k in hits:
                c["correct"]+=int(row.members[0].candidates[found.index(k)].assessment.quality==q)
        if "DEMONSTRATED" not in gold.values():
            c["negative"]+=1
            c["false_support"]+=int(row.outcome=="SUPPORTED")
        save(f"{folder}/retrieval/{i}.json",asdict(row))
    return c


def run(folder):
    import torch
    torch.set_num_threads(3)
    stats={}
    index=taxonomy.load()
    report=dict(taxonomy=index.fingerprint,load=index.load_ms,compile=index.index_ms)
    report["parsing"]=documents(folder,stats)
    for split in ("development","holdout"):
        data=extraction(split,stats)
        save(folder+"/"+split+".json",data)
        report[split]=data["counts"]
    job=next(jobs("development"))[1]
    raw=extract_text(ROOT/"documents/lab.pdf")
    for label in ("cold","warm"):
        result=timed(stats,label,analyze_texts,raw,job,config=CONFIG)
    save(folder+"/support.json",result.to_dict())
    save(folder+"/kafka.json",SemanticMatcher(config=CONFIG).matrix(["Kafka"],[r.evidence for r in result.evidence]).tolist())
    report["retrieval"]=probes(stats,folder)
    for name,cases in [("811dev",[c for c in evaluate811.cases() if c[0]=="development"]),
                       ("811hold",[c for c in evaluate811.cases() if c[0]=="holdout"]),
                       ("81dev",list(evaluate81.development())),("81hold",list(evaluate81.annotated("holdout")))]:
        results=[metrics74.pair(j,g,list(map(asdict,rows)),asdict(meta)) for _,_,j,g,_ in cases
                 for rows,meta in [extract_job(j,"local")]]
        report[name]=metrics74.aggregate(results)
    save(folder+"/ms.json",stats)
    save(folder+"/metrics.json",report)


if __name__=="__main__":
    assert os.getenv("HF_HUB_OFFLINE")=="1"
    folder=sys.argv[1]
    assert folder in ("baseline","current")
    manifest=ROOT/"baseline/identity.json"
    if folder=="baseline" and not manifest.exists():
        save("baseline/identity.json",dict(commit="d791237",files=inventory(),
             dataset=sha256(DATA.read_bytes()).hexdigest()))
    frozen=json.loads(manifest.read_bytes())
    assert frozen["dataset"]==sha256(DATA.read_bytes()).hexdigest()
    with patch("src.provider.http.client.HTTPSConnection",side_effect=AssertionError()) as transport:
        run(folder)
        transport.assert_not_called()
    assert inventory()==frozen["files"]
    print("History verified",len(frozen["files"]))
