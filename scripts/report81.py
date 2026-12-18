"""Project only synthetic local results and compatible historical measurements."""
from hashlib import sha256
import json
from pathlib import Path

from .evaluate81 import OUT, LAYERS, save
from src.taxonomy import load


def read(path):
    return json.loads((OUT/path).read_bytes())


def main():
    archive=OUT/"baseline/inventory.json"
    comparison={}
    if archive.exists():
        original=read("baseline/inventory.json")
        if not all(sha256(Path(k).read_bytes()).hexdigest()==v for k,v in original.items()):
            raise ValueError("Historical artifact changed")
        old=read("baseline/reports/summary.json")
        for k,name in [("historical","phase73"),("current","phase74")]:
            comparison[name]={case:{field:old[k][case][field] for field in ("status","metrics")}
                              for case in ("short","long")}
    for mode in LAYERS:
        comparison[mode]={}
        for r in read("development/"+mode+".json"):
            if r["title"] in ("devops","short"):
                comparison[mode][r["title"]]=dict(metrics=r["metrics"],counts=r["counts"])
                if mode=="local" and r["title"]=="devops":
                    save(OUT/"diagnostics/devops.json",r)
    for split in ("development","holdout"):
        details=[]
        for r in read(split+"/local.json"):
            flags=[d for d in r["decisions"] if d["decision"]!="strict" or d["differences"]]
            review=[s for s in r["extraction"]["local"]["statements"] if s["decision"]=="review"]
            details.append(dict(title=r["title"],split=r["split"],flags=flags,review=review,
                           audit=[c for c in r["checks"] if not c["supported"] or not c["valid_span"]]))
        save(OUT/"diagnostics"/(split+".json"),details)
    idx=load()
    save(OUT/"reports/comparison.json",dict(results=comparison,live_hybrid="not authorized",
         limitations=["synthetic only","no live enrichment accuracy","legacy alias audit",
                      "partial coverage of duties, fields of study and ambiguous statements"],
         taxonomy=dict(load_ms=idx.load_ms,index_ms=idx.index_ms,surfaces=len(idx.names))))


if __name__=="__main__":
    main()
