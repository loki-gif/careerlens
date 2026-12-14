"""Synthetic policy checks, independent of candidate retrieval."""
import argparse
import json
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
from math import fsum, isclose
from pathlib import Path

from .config import AnalysisConfig, ScoringPolicy
from .schemas import (AnalysisMetadata, AnalysisResult, EvidenceAssessment, EvidenceCandidate,
                      JobRequirement, MemberMatchResult, Priority, QualificationAssessment,
                      RequirementResult)
from .scoring import score_analysis

ROOT = Path(__file__).resolve().parents[1] / "tests"
LABELS = dict(R="REQUIRED_EVIDENCE_GAP", P="PREFERRED_EVIDENCE_GAP", U="UNSPECIFIED_EVIDENCE_GAP",
              F="CONTRADICTORY_EVIDENCE", A="PARTIAL_REQUIREMENT", S="ALTERNATIVE_SATISFIED",
              M="MENTION_WITHOUT_DEMONSTRATION", L="LIMITED_EXPOSURE", Q="QUALIFICATION_UNVERIFIED",
              B="QUALIFICATION_BELOW_REQUIREMENT", H="MANUAL_REVIEW")
PRIORITY = {p.value[0]: p for p in Priority}
QUALIFICATIONS = {
    "Y": ("duration", "3 years", "MET"), "B": ("duration", "3 years", "BELOW"),
    "T": ("duration", "3 years", "UNVERIFIED"), "V": ("proficiency", "advanced", "UNVERIFIED"),
    "E": ("education", "degree", "COMPLETED"), "O": ("education", "degree", "ONGOING"),
    "K": ("certification", "credential", "UNVERIFIED")}
CONFIG = AnalysisConfig(matching_mode="hybrid", scoring=True)


def cases(split):
    file = "dev" if split == "development" else split
    return json.loads((ROOT / f"scoring_{file}.json").read_text(encoding="utf8"))


def fixture_member(name, code):
    quality = {"C": "CONTEXTUAL", "M": "MENTION_ONLY", "N": "NEGATED", "L": "LEARNING_OR_FAMILIARITY",
               "X": "INSUFFICIENT", "H": "CONTEXTUAL", "V": "MENTION_ONLY", "K": "INSUFFICIENT",
               "O": "LEARNING_OR_FAMILIARITY"}.get(code, "DEMONSTRATED")
    outcome = ("NOT_ASSESSABLE" if code in "FHBTOVK" else "MENTION_ONLY" if code in "CML"
               else "NO_EVIDENCE_RETRIEVED" if code in "NX" else "SUPPORTED")
    constraints = [QualificationAssessment(*QUALIFICATIONS[code])] if code in QUALIFICATIONS else []
    claims = [] if code in "XK" else [quality]
    if code in "FZ":
        claims.append("NEGATED" if code == "F" else quality)
    candidates = [EvidenceCandidate(f"E{i}", "EXACT", .2, [], EvidenceAssessment(q, q, q), q)
                  for i, q in enumerate(claims, 1)]
    return MemberMatchResult(name, candidates, quality, constraints, outcome, outcome)


def fixture(spec):
    rows = []
    for index, group in enumerate(spec.split(";") if spec else [], 1):
        p, expression, codes = group.split()
        relation = "ANY_OF" if "|" in expression else "ALL_OF" if "+" in expression else "SINGLE"
        names = tuple(expression.replace("|", "+").split("+"))
        members = [fixture_member(n, c) for n, c in zip(names, codes, strict=True)]
        req = JobRequirement(str(index), expression, PRIORITY[p], skills=names, relationship=relation,
                             duration="3 years" if codes in ("Y", "T", "B") else None,
                             proficiency="advanced" if "V" in codes else None,
                             category="EDUCATION" if codes in ("E", "O") else
                             "CERTIFICATION" if codes == "K" else "TECHNICAL_SKILL")
        rows.append(RequirementResult(req, [], members, members[0].outcome))
    return AnalysisResult(rows, [], AnalysisMetadata(CONFIG, len(rows), 0, 0, 0, [], matching_mode="hybrid"))


def values(score):
    return [score.assessable_alignment, score.coverage, score.lower, score.upper]


def error(a, b):
    if a is None or b is None:
        return 0 if a == b else 1
    return abs(a - float(Fraction(b)))


def invariants(result, score):
    groups = score.contributions
    total = score.total_weight
    known = score.assessable_weight
    checks = {
        "reconciliation": all((
            isclose(total, known + score.unresolved_weight),
            isclose(total * (score.lower or 0), fsum(g.lower * g.weight for g in groups)),
            isclose(total * (score.upper or 0), fsum(g.upper * g.weight for g in groups)),
            isclose(known * (score.assessable_alignment or 0),
                    fsum(g.score * g.weight for g in groups if g.score is not None)),
            all(g.weighted_lower == g.weight*g.lower and g.weighted_upper == g.weight*g.upper
                for g in groups))),
        "range": all(v is None or 0 <= v <= 1 for v in values(score) + list(score.coverage_by_priority.values())),
        "bounds": (not total or score.lower <= score.upper) and all(
            0 <= item.lower <= item.upper <= 1 for g in groups for item in [g, *g.members]),
        "repeat": score == score_analysis(result),
        "requirement_order": score == score_analysis(replace(result, results=result.results[::-1])),
        "duplicate_requirement": score == score_analysis(replace(result, results=result.results*2))
    }
    for key in ("duplicate_evidence", "evidence_order"):
        copy = deepcopy(result)
        for row in copy.results:
            for m in row.members:
                m.candidates = m.candidates*2 if key == "duplicate_evidence" else m.candidates[::-1]
        checks[key] = score == score_analysis(copy)
    return checks


def evaluate(split):
    rows = cases(split)
    expected, actual = set(), set()
    failures, errors, comparisons = {}, [], {}
    false_mandatory = 0
    for name, spec, *targets, labels in rows:
        result = fixture(spec)
        score = score_analysis(result)
        for key, passed in invariants(result, score).items():
            if not passed:
                failures.setdefault(key, []).append(name)
        comparisons[name] = {"expected": targets, "actual": values(score)}
        errors.extend(error(a, b) for a, b in zip(values(score), targets, strict=True))
        for label in labels.split():
            rid, member, tag = label.split(":")
            expected.add((name, rid, member, LABELS[tag]))
        satisfied = {label.split(":")[0] for label in labels.split() if label.endswith(":S")}
        for gap in score.gaps:
            actual.add((name, gap.requirement_id, gap.member or "-", gap.category))
            if gap.category != LABELS["S"] and gap.requirement_id in satisfied:
                false_mandatory += 1
    tp = len(actual & expected)
    by_label = {}
    for label in LABELS.values():
        gold = {r for r in expected if r[-1] == label}
        pred = {r for r in actual if r[-1] == label}
        by_label[label] = dict(expected=len(gold), detected=len(gold & pred),
                               accuracy=1-len({r[0] for r in gold ^ pred})/len(rows))
    progression = [score_analysis(fixture("R Test " + c)).lower for c in "XNLMCD"]
    metrics = {}
    for i, key in enumerate(("alignment", "coverage", "lower", "upper")):
        series = errors[i::4]
        metrics[key] = dict(mean_absolute_error=fsum(series)/len(series), maximum=max(series))
    return dict(cases=len(rows), comparisons=comparisons, errors_by_metric=metrics,
                mean_error=fsum(errors)/len(errors),
                max_error=max(errors), invariant_failures=failures, monotonic=progression == sorted(progression),
                precision=tp/len(actual) if actual else None, recall=tp/len(expected),
                f1=2*tp/(len(actual)+len(expected)), by_category=by_label, false_mandatory=false_mandatory,
                discrepancies=sorted(expected ^ actual))


def sensitivity():
    inputs = {name: fixture(spec) for name, spec, *_ in cases("development")}
    base = {name: score_analysis(item) for name, item in inputs.items()}
    changes = {}
    for field, options in dict(required=[2, 4], preferred=[.5, 1.5],
                               mention_only=[0, .5], contextual=[.25, .75]).items():
        for v in options:
            policy = replace(ScoringPolicy(), **{field: v})
            changes[f"{field}={v}"] = {
                name: score_analysis(item, policy).assessable_alignment - base[name].assessable_alignment
                for name, item in inputs.items() if base[name].assessable_alignment is not None}
    changes["uncertainty_width"] = {k: s.upper - s.lower for k, s in base.items() if s.unresolved_weight}
    return {key: {n: round(delta, 6) for n, delta in row.items() if abs(delta) > 1e-12} for key, row in changes.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=["development", "holdout", "documents"], required=True)
    parser.add_argument("--real-model", action="store_true", help="Use MiniLM for documents only")
    args = parser.parse_args()
    if args.dataset == "documents":
        from .evaluate_documents import evaluate_documents
        report = evaluate_documents(args.real_model)
    else:
        report = evaluate(args.dataset)
        if args.dataset == "development":
            report["sensitivity"] = sensitivity()
    print(json.dumps(report, indent=2, allow_nan=False))
