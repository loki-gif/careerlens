"""Additional offline checks. Never run historical scripts with their default output paths."""
import json
import os
import shutil
from dataclasses import asdict
from pathlib import Path
from statistics import median
from unittest.mock import patch

from pypdf import PdfReader, PdfWriter, Transformation

from . import evaluate82, evaluate83 as ev
from .build_taxonomy import build
from src import taxonomy
from src.extraction import extract_job
from src.scoring import score_analysis


def verify_taxonomy():
    out=ev.ROOT/"taxonomy"
    out.mkdir(exist_ok=True)
    shutil.copyfile(taxonomy.ROOT/"technology_supplement.json",out/"technology_supplement.json")
    manifest=build(Path("outputs/phase81/baseline/software_skills.csv"),out)
    assert manifest==taxonomy.manifest()
    assert (out/"concepts.json").read_bytes()==(taxonomy.ROOT/"concepts.json").read_bytes()
    return manifest["sha256"]


def review():
    evaluate82.ROOT=ev.ROOT/"review"
    stats={}
    times={}
    with patch("src.provider.http.client.HTTPSConnection",side_effect=AssertionError()) as transport, \
            evaluate82.TestClient(evaluate82.main.create_app(),base_url="http://127.0.0.1") as client:
        for case in evaluate82.CASES:
            stats[case],times[case]=evaluate82.run(client,case,transport)
        transport.assert_not_called()
    ev.save("review/checks.json",stats)
    ev.save("performance/revisions.json",times)
    return len(stats)


def layout():
    # Sequential text objects in separate columns. This cannot test arbitrary reading order.
    path=ev.ROOT/"documents/columns.pdf"
    writer=PdfWriter()
    page=writer.add_blank_page(width=1224,height=792)
    for i in range(2):
        side=PdfReader(path.with_name(f"page{i}.pdf")).pages[0]
        page.merge_transformed_page(side,Transformation().translate(tx=612*i))
    writer.write(str(path))
    raw=ev.extract_text(path)
    rows=ev.extract_structured_evidence(ev.clean_text(raw),include_short=True)
    ev.save("parsing/columns.json",dict(raw=raw,rows=rows))
    return sum(any(r["evidence"]==t for r in rows) for t in ev.EXPECTED)


def ablate():
    from src import local_requirement_extraction as local, hybrid_matching
    stats={}
    with patch.object(local,"extend",lambda st,index:[m for m in st.mentions if not m.ambiguous]):
        stats["without_phrases"]=ev.extraction("development",{})["counts"]
    with patch.object(hybrid_matching,"related_context",lambda *_:None):
        stats["without_links"]=ev.probes({},"ablation/no_links")
    ev.save("ablation/summary.json",stats)


def support():
    job=next(ev.jobs("development"))[1]
    rows,meta=extract_job(job,"local")
    stats={}
    raw=ev.extract_text(ev.ROOT/"documents/lab.pdf")
    result=ev.analyze_texts(raw,job,config=ev.CONFIG)
    matcher=ev.SemanticMatcher(config=ev.CONFIG)
    for _ in range(4):
        ev.timed(stats,"semantic",matcher.matrix,["Kafka","SQL"],[r.evidence for r in result.evidence])
    # Omitted lexical match under the fixed threshold on a longer damaged claim.
    sample="Developed reporting infrastructure for billing and analytics using a Kafka-\ncompatible Redpanda pipeline for daily inventory updates."
    damaged=sample.replace("-\n","")
    repaired=ev.clean_text(sample)
    diagnostic={}
    for name,text in (("damaged",damaged),("repaired",repaired)):
        r=ev.analyze_texts("Projects\nRelay\n- "+text,"Required:\nKafka",config=ev.CONFIG)
        diagnostic[name]=dict(similarity=matcher.matrix(["Kafka"],[text]).tolist(),result=asdict(r.results[0]))
    ev.save("diagnostics/compatibility.json",diagnostic)
    ev.save("performance/semantic.json",stats)
    # Independent expectations for explicit support-job constraints and gaps.
    constrained=[m for g in result.results for m in g.members if g.requirement.proficiency]
    assert len(constrained)==8 and all(any(q.status=="UNVERIFIED" for q in m.constraints) for m in constrained)
    assert result.alignment==score_analysis(result)
    assert all(s.text==job[s.start:s.end] for r in rows for s in r.sources)
    expected={"SQL","data modeling","log analysis","spreadsheets","office productivity tools",
              "Java","Kafka","Apache Cassandra"}
    actual={g.member for g in result.alignment.gaps if g.category=="QUALIFICATION_UNVERIFIED"}
    assert actual==expected,actual
    return dict(unverified=len(constrained),qualification_gaps=len(actual),semantic_ms=median(stats["semantic"]))


def report(folder):
    data=json.loads((ev.ROOT/folder/"metrics.json").read_bytes())
    for split in ["development","holdout"]:
        c=data[split]
        for name,key in [("canonical","hit"),("strict","strict")]:
            c[name+"_prf"]=[round(v*100,2) for v in (c[key]/c["pred"],c[key]/c["gold"],2*c[key]/(c["pred"]+c["gold"]))]
        print(folder,split,c)
    for name in ["81dev","81hold","811dev","811hold"]:
        print(name,data[name]["metrics"]["canonical"])
    print(data["retrieval"])
    a=json.loads((ev.ROOT/folder/"support.json").read_bytes())["alignment"]
    print([a[k] for k in ("assessable_alignment","lower","upper","coverage")])
    print([(r["requirement_ids"][0],r["weight"],r["weighted_lower"],r["weighted_upper"]) for r in a["contributions"]])
    print({k:round(median(v),4) for k,v in json.loads((ev.ROOT/folder/"ms.json").read_bytes()).items()})
    ev.save("comparisons/"+folder+".json",data)


if __name__=="__main__":
    import torch
    torch.set_num_threads(3)
    assert os.getenv("HF_HUB_OFFLINE")=="1"
    for folder in ("baseline","current"):
        report(folder)
    with patch("src.provider.http.client.HTTPSConnection",side_effect=AssertionError()) as guard:
        ablate()
        checks=dict(taxonomy=verify_taxonomy(),columns=layout(),review=review(),support=support())
        guard.assert_not_called()
    historical=json.loads((ev.ROOT/"baseline/identity.json").read_bytes())["files"]
    assert historical==ev.inventory()
    checks.update(history=len(historical),external=guard.call_count)
    ev.save("reports/verification.json",checks)
    print(checks)
