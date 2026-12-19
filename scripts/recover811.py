"""One bounded continuation of the reviewed three-request synthetic run."""
import argparse
from hashlib import sha256
import os
from pathlib import Path

from .evaluate811 import MODEL, OUT, cases, freeze, hashes, identity, read, save, total
from .live811 import Ledger, PIN, ROOT, run_case

NEXT = OUT / "continuation811"
MODES = ("hybrid", "dynamic")
RETRY = {"hybrid": 3, "dynamic": 2}
PARENT = "63ef163dea90ef69bccf80bf4f293b13ea14b0ddffbf6f1241a016915942b3b4"


def source_run():
    files = {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
             for p in ROOT.rglob("*.json")}
    if files.get("ledger.json") != PARENT:
        raise ValueError("Unexpected parent ledger")
    parent = read(ROOT/"ledger.json")
    stamp = dict(dataset=freeze(), **identity())
    old = parent["identity"]
    if stamp["dataset"] != PIN or old != read(OUT/"current/identity.json"):
        raise ValueError("Unexpected baseline")
    changed = {k for k in old["code"].keys() | stamp["code"].keys()
               if old["code"].get(k) != stamp["code"].get(k)}
    reviewed = {
        "src/provider.py": "a34c6e63b93d613daa43b239d34126cea5992157dbc003a98112bfa8040e1c00",
        "src/extraction_plan.py": "ac6e7af3d180d689b0244f562531922a73e74d22fb05d0954b313903e4e35473",
    }
    if ({k:stamp["code"].get(k) for k in changed} != reviewed
            or dict(stamp,code=old["code"]) != old):
        raise ValueError("Unreviewed change to extraction or evaluation")
    stamp.update(parent=files, driver=hashes([Path("scripts/recover811.py")]))
    path = NEXT/"ledger.json"
    if not path.exists():
        if any(NEXT.glob("*/[0-9][0-9].json")):
            raise ValueError("Missing continuation ledger")
        save(path,dict(parent,identity=stamp))
    ledger = Ledger(path,32,stamp)
    if not parent["used"] <= ledger.data["used"] <= 32:
        raise ValueError("Reservation count outside authorized range")
    return ledger


def records(root, mode):
    return {int(p.stem):read(p) for p in sorted((root/mode).glob("[0-9][0-9].json"))}


def status(r):
    if r["counts"]["invalid_spans"] or (r["extraction"]["requested_mode"]=="hybrid"
                                         and r["delta"]["lost"]):
        return "unsafe"
    if r["counts"]["failed"]:
        return "failed"
    if r["counts"]["partial"] or r["extraction"]["fallback"]:
        return "partial"
    return "complete"


def compare_cases(groups):
    """Identical IDs only. No metric is defined for an empty intersection."""
    common = sorted(set.intersection(*(set(g) for g in groups.values())))
    for i in common:
        first = next(iter(groups.values()))[i]
        if any(g[i]["name"] != first["name"] or g[i]["local"]["rows"] != first["local"]["rows"]
               for g in groups.values()):
            raise ValueError("Incompatible cases")
    complete = [i for i in common if all(status(g[i])=="complete" for g in groups.values())]
    def score(ids):
        if not ids:
            return None
        rows = {mode:[g[i] for i in ids] for mode,g in groups.items()}
        rows["local"] = [r["local"] for r in next(iter(rows.values()))]
        return dict(ids=ids, scores={mode:total(items) for mode,items in rows.items()})
    return dict(complete=score(complete), failure_aware=score(common),
                statuses={mode:{i:status(r) for i,r in g.items()} for mode,g in groups.items()})


def report(ledger):
    parent = {m:records(ROOT,m) for m in MODES}
    latest = {m:parent[m] | records(NEXT,m) for m in MODES}
    result = dict(used=ledger.data["used"],remaining=32-ledger.data["used"])
    for label,groups in (("original",parent),("latest",latest)):
        result[label] = {"three_way":compare_cases(groups)}
        for mode,group in groups.items():
            result[label][mode] = compare_cases({mode:group})
        for split in ("development","holdout"):
            result[label][split] = compare_cases({m:{i:r for i,r in group.items() if r["split"]==split}
                                                  for m,group in groups.items()})
    save(NEXT/"comparison.json",result)
    print("Cumulative reservations:",result["used"],"Remaining:",result["remaining"])


def reviewed_failure(r):
    events = r["extraction"]["diagnostics"]
    return (status(r) in ("failed","partial") and len(events)==1 and
            events[0].get("http")==400 and events[0].get("code")=="PROVIDER_SCHEMA_REJECTED"
            and not r["proposals"])


def resume(mode, ledger, limit, retry_only):
    ledger.limit = limit
    prior = records(ROOT,mode)
    done = records(NEXT,mode)
    data = list(cases())
    retry = RETRY[mode]
    if not reviewed_failure(prior[retry]):
        raise ValueError("Expected original schema rejection without accepted proposals")
    other = "dynamic" if mode == "hybrid" else "hybrid"
    for r in (*prior.values(), *done.values(), *records(NEXT,other).values()):
        if status(r)=="unsafe" or any(d.get("schema_error")=="invalid_json_schema"
                                      for d in r["extraction"]["diagnostics"]):
            raise ValueError("Safety or schema failure requires investigation")
    if retry not in done and not retry_only:
        raise ValueError("Run the single failed-case probe first")
    # Give short jobs in both splits a chance before the multi-chunk DevOps description.
    order = [retry] if retry_only else [i for i in range(len(data)) if i!=1]+[1]
    for i in order:
        if i in done or (i in prior and i!=retry):
            continue
        if ledger.data["used"]>=limit:
            print("Cumulative cap reached")
            return
        key = f"{mode}/{i:02}.json"
        result = run_case(data[i],mode,ledger,key)
        save(NEXT/key,result)
        ledger.finish()
        print(mode,i,status(result))
        if status(result)!="complete":
            print("Review saved diagnostics before resuming. No automatic retry.")
            return


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=MODES)
    parser.add_argument("--permission",choices=["synthetic-jobs"])
    parser.add_argument("--budget",type=int,choices=range(4,33))
    parser.add_argument("--retry-only",action="store_true")
    args=parser.parse_args()
    if args.mode and (not args.permission or not args.budget or os.getenv("CAREERLENS_LIVE")!="1"):
        parser.error("Live mode requires permission, cumulative budget and live enablement")
    NEXT.mkdir(parents=True,exist_ok=True)
    lock=NEXT/"writer.lock"
    lock.touch(exist_ok=False)
    try:
        ledger=source_run()
        pending=ledger.data["pending"]
        if pending:
            if not (NEXT/pending).is_file():
                raise RuntimeError("Unresolved reservation. Do not repeat transport.")
            ledger.finish()
        if args.mode:
            if not os.getenv("GROQ_API_KEY","").strip() or os.getenv("GROQ_MODEL",MODEL)!=MODEL:
                parser.error("Missing Groq credential or unexpected model")
            resume(args.mode,ledger,args.budget,args.retry_only)
        report(ledger)
    finally:
        lock.unlink()


if __name__=="__main__":
    main()
