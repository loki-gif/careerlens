"""Local, member-level retrieval and claim assessment benchmark."""
import argparse
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
from time import perf_counter

from .config import AnalysisConfig, MATCHING_MODES
from .evidence_quality import LEVELS
from .hybrid_matching import hybrid_match
from .schemas import JobRequirement, Priority, ResumeEvidence
from .semantic_matching import SemanticMatcher


def ratio(num, den):
    return round(num / den, 5) if den else None


def retrieval(ranked, relevant, k):
    """Return additive statistics for one query. Rank IDs are unique."""
    ranks = [i for i, key in enumerate(ranked[:k], 1) if key in relevant]
    return Counter(queries=1, positives=int(bool(relevant)), relevant=len(relevant),
                   returned=len(ranked[:k]), hits=len(ranks), covered=int(bool(ranks)),
                   rr=1/ranks[0] if ranks else 0,
                   ap=sum(i/r for i, r in enumerate(ranks, 1))/len(relevant) if relevant else 0)


def quality_stats(pairs):
    matrix = {a: {b: pairs[a, b] for b in LEVELS} for a in LEVELS}
    classes = {}
    correct = 0
    for level in LEVELS:
        tp = pairs[level, level]
        correct += tp
        predicted = sum(row[level] for row in matrix.values())
        gold = sum(matrix[level].values())
        classes[level] = dict(precision=ratio(tp, predicted), recall=ratio(tp, gold),
                              f1=ratio(2*tp, predicted+gold), support=gold)
    f1 = [v["f1"] for v in classes.values() if v["f1"] is not None]
    demo = classes["DEMONSTRATED"]
    return dict(accuracy=ratio(correct, sum(pairs.values())), macro_f1=ratio(sum(f1), len(f1)),
                per_class=classes, confusion_matrix=matrix,
                false_positive_demo_rate=ratio(sum(row["DEMONSTRATED"] for name, row in matrix.items()
                                                   if name != "DEMONSTRATED"),
                                               sum(pairs.values()) - demo["support"]))


def evaluate(dataset, config, model=None):
    start = perf_counter()
    hybrid = config.matching_mode == "hybrid"
    file = Path(__file__).resolve().parents[1] / "tests" / (
        "evidence_matching_dev.json" if dataset == "development" else "evidence_matching_holdout.json")
    cases = json.loads(file.read_text(encoding="utf-8"))
    matcher = SemanticMatcher(config=config, model=model)
    init = perf_counter()
    encoder = matcher.model
    init_ms = (perf_counter()-init)*1000
    totals, pairs, errors = Counter(), Counter(), []
    match_seconds = 0
    for i, case in enumerate(cases, 1):
        req = JobRequirement(id=f"R{i}", priority=Priority.REQUIRED, **case["requirement"])
        records = [ResumeEvidence(**{k: v for k, v in e.items() if k != "id"}) for e in case["evidence"]]
        assert [e["id"] for e in case["evidence"]] == [f"E{j+1}" for j in range(len(records))]
        begin = perf_counter()
        if hybrid:
            group = hybrid_match([req], records, config, encoder)[0]
            totals[req.relationship] += 1
            totals[req.relationship + "_ok"] += group.outcome == case["outcome"]
            totals["group_ok"] += group.outcome == case["outcome"]
            if group.outcome != case["outcome"]:
                errors.append([i, "group", case["outcome"], group.outcome])
        else:
            rows = matcher.calculate_similarity(req.skills, case["evidence"])
        match_seconds += perf_counter()-begin
        for j, gold in enumerate(case["members"]):
            relevant = gold["relevant"]
            if hybrid:
                member = group.members[j]
                ranked = [c.evidence_id for c in member.candidates]
                totals["member_ok"] += member.outcome == gold["outcome"]
                if member.outcome != gold["outcome"]:
                    errors.append([i, member.text, gold["outcome"], member.outcome])
                checks = {q.kind: q.status for q in member.constraints}
                for key, expected in gold["constraints"].items():
                    totals["constraints"] += 1
                    totals["constraint_ok"] += checks.get(key) == expected
                for c in member.candidates:
                    actual = c.assessment.quality
                    expected = relevant.get(c.evidence_id, "INSUFFICIENT")
                    pairs[expected, actual] += 1
                    if expected != actual:
                        errors.append([i, member.text, c.evidence_id, expected, actual])
                    if actual == "DEMONSTRATED":
                        totals["strong"] += 1
                        totals["unsupported"] += expected != actual
            else:
                ranked = []
                for hit in rows[j]["matches"]:
                    key = next(e["id"] for e in case["evidence"] if all(
                        e[k] == hit[k] for k in ("evidence", "section", "source_type", "source_title")))
                    ranked.append(key)
                    if hit["classification"].startswith("STRONG"):
                        totals["strong"] += 1
                        totals["unsupported"] += relevant.get(key) != "DEMONSTRATED"
            totals.update(retrieval(ranked, relevant, config.top_k))
            misses, extra = set(relevant)-set(ranked), set(ranked)-set(relevant)
            if misses or extra:
                errors.append([i, gold["text"], "miss", sorted(misses), "extra", sorted(extra)])
    t = totals
    return dict(dataset=dataset, mode=config.matching_mode, cases=len(cases), k=config.top_k,
                threshold=config.hybrid_min_similarity if hybrid else config.min_similarity,
                queries=t["queries"], hits=t["hits"], returned=t["returned"], relevant=t["relevant"],
                precision_at_k=ratio(t["hits"], t["queries"]*config.top_k),
                returned_precision=ratio(t["hits"], t["returned"]),
                recall_at_k=ratio(t["hits"], t["relevant"]), mrr=ratio(t["rr"], t["positives"]),
                map_at_k=ratio(t["ap"], t["positives"]), coverage=ratio(t["covered"], t["positives"]),
                false_retrieval_rate=ratio(t["returned"]-t["hits"], t["returned"]),
                strong=t["strong"], unsupported_strong_rate=ratio(t["unsupported"], t["strong"]),
                quality=quality_stats(pairs) if hybrid else None,
                outcomes=dict(member=ratio(t["member_ok"], t["queries"]),
                              overall=ratio(t["group_ok"], len(cases)),
                              constraints=ratio(t["constraint_ok"], t["constraints"]),
                              **{key: ratio(t[key+"_ok"], t[key]) for key in ("SINGLE", "ALL_OF", "ANY_OF")}
                              ) if hybrid else None,
                init_ms=round(init_ms, 2), matching_ms=round(match_seconds*1000, 2),
                total_ms=round((perf_counter()-start)*1000, 2), errors=errors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=MATCHING_MODES, default="semantic")
    parser.add_argument("--dataset", choices=("development", "holdout"), default="development")
    parser.add_argument("--sweep", action="store_true", help="Hybrid development thresholds only")
    args = parser.parse_args()
    cfg = AnalysisConfig(matching_mode=args.mode)
    if args.sweep:
        if args.dataset != "development" or args.mode != "hybrid":
            parser.error("Use --sweep only for hybrid development.")
        print(json.dumps([evaluate(args.dataset, replace(cfg, hybrid_min_similarity=x))
                          for x in (.25, .35, .45, .55, .65)], indent=2))
    else:
        print(json.dumps(evaluate(args.dataset, cfg), indent=2))
