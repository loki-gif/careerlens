"""Versioned synthetic evaluation. Do not feed report data into extraction."""
from collections import Counter
import re

from .grounding import audit
from src.dynamic_requirement_extraction import identity, normalize, task_context

VERSION = "group-v2-form-spans"


def key(r, canonical=False):
    transform = str.lower
    if canonical:
        transform = normalize if r["category"] in ("CERTIFICATION","EDUCATION") else identity
    return tuple(sorted(transform(t) for t in r["skills"])), r["relationship"]


def pair(job, labels, predictions, meta):
    gold = [dict(r, id=f"G{i}", source_text=text) for i,(text,r) in enumerate(labels.items(),1)]
    checks = [audit(job,r) for r in predictions]
    counts = Counter(expected=len(gold), returned=len(predictions),
                     spans=sum(c["valid_span"] for c in checks),
                     supported=sum(c["supported"] for c in checks))
    for name in ("requests","retries","semantic_requests","omission_requests","corrective","rejected",
                 "recovered","remaining_rejected","elapsed_ms","duplicates"):
        counts[name] = meta.get(name,0)
    counts["tokens"] = meta.get("usage",{}).get("total_tokens",0)
    counts["initial_gaps"] = len(meta.get("initial_uncovered",[]))
    counts["filled"] = len(meta.get("recovered_lines",[]))
    counts["rows"] = counts["returned"] + counts["duplicates"] + counts["rejected"]
    counts["failed"] = int(meta.get("status")=="FAILED")
    counts["partial"] = int(meta.get("status")=="PARTIAL_EXTRACTION")
    counts["jobs"] = 1
    unused = set(range(len(predictions)))
    linked = {}
    # Reserve exact matches before resolving aliases and diagnostic-only source links.
    for mode in ("strict","canonical","same_source"):
        for i,g in enumerate(gold):
            if i in linked:
                continue
            for j in sorted(unused):
                r = predictions[j]
                same = any(s["text"] == g["source_text"] for s in r["sources"])
                if (same if mode=="same_source" else key(g,mode=="canonical")==key(r,mode=="canonical")):
                    linked[i] = j,mode
                    unused.remove(j)
                    break
    decisions = []
    seen = set()
    for j,r in enumerate(predictions):
        signature = (key(r,True),r["duration"],r["proficiency"],task_context(r["source_text"] or ""))
        checks[j]["duplicate"] = signature in seen
        counts["duplicate_outputs"] += int(signature in seen)
        seen.add(signature)
    for i,g in enumerate(gold):
        j,mode = linked.get(i,(None,"missing"))
        r = predictions[j] if j is not None else None
        hit = mode in ("strict","canonical")
        counts["strict"] += int(mode=="strict")
        counts["canonical"] += int(hit)
        reason = mode
        if mode=="same_source":
            if g["relationship"] != r["relationship"]:
                reason = "relationship mismatch"
            elif g["category"] in ("EDUCATION","EXPERIENCE","CERTIFICATION"):
                reason = "qualification mismatch"
            elif r["category"] == "RESPONSIBILITY" or g["category"] == "RESPONSIBILITY":
                reason = "responsibility wording"
            else:
                reason = "different member wording"
        elif mode=="canonical":
            reason = "normalization mismatch"
        elif mode=="missing":
            reason = "no accepted prediction"
        differences = []
        for prop in ("priority","category","relationship","duration","proficiency","members",
                     "eligibility","illustration"):
            if prop in ("duration","proficiency") and not g[prop]:
                continue
            if prop=="eligibility" and g["category"] not in ("EDUCATION","EXPERIENCE","CERTIFICATION"):
                continue
            if prop=="illustration" and not re.search(r"such as|e\.g\.|including",g["source_text"],re.I):
                continue
            counts[prop+"_n"] += 1
            if prop=="members":
                ok = r and key(g,True)[0]==key(r,True)[0]
            elif prop=="eligibility":
                ok = hit and g["category"]==r["category"] and g["duration"]==r["duration"]
            elif prop=="illustration":
                ok = hit and not any(p["source_text"]==g["source_text"] and
                                     key(p,True)!=key(g,True) for p in predictions)
            else:
                ok = r and r[prop]==g[prop]
            if ok:
                counts[prop] += 1
            else:
                differences.append(prop)
        decisions.append(dict(gold=g,prediction=r,decision=mode,reason=reason,differences=differences))
    for j in sorted(unused):
        decisions.append(dict(gold=None,prediction=predictions[j],decision="extra",
                              reason="duplicate" if checks[j]["duplicate"] else "unmatched"))
    counts["strict_unmatched"] = counts["returned"] - counts["strict"]
    counts["missing_gold"] = counts["expected"] - counts["strict"]
    counts["invalid_spans"] = counts["returned"] - counts["spans"]
    counts["unsupported"] = counts["returned"] - counts["supported"]
    return dict(counts=dict(counts),metrics=metrics(counts),decisions=decisions,
                checks=[dict(id=r["id"],**v) for r,v in zip(predictions,checks)],
                strict_miss_reasons=dict(Counter(d["reason"] for d in decisions if d["decision"]!="strict")),
                extraction=meta)


def metrics(c):
    def ratio(x,y):
        return x/y if y else None
    n,m = c["returned"],c["expected"]
    out = {}
    for name in ("strict","canonical"):
        v = c[name]
        out[name] = dict(precision=ratio(v,n),recall=ratio(v,m),f1=ratio(2*v,n+m))
    out.update({k[:-2]:ratio(c[k[:-2]],v) for k,v in c.items() if k.endswith("_n")})
    out.update(span_validity=ratio(c["spans"],n),support=ratio(c["supported"],n),
               unsupported=ratio(n-c["supported"],n),duplicate_rate=ratio(c["duplicate_outputs"],n),
               rejected_rate=ratio(c["rejected"],c["rows"]),recovery=ratio(c["filled"],c["initial_gaps"]),
               partial_rate=ratio(c["partial"],c["jobs"]),failure_rate=ratio(c["failed"],c["jobs"]))
    return out


def aggregate(reports):
    totals = Counter()
    for report in reports:
        totals.update(report["counts"])
    return dict(metrics=metrics(totals),counts=dict(totals))
