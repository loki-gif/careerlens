import argparse
import json
import sys
from pathlib import Path

from .analysis_service import AnalysisError, DocumentError, analyze_documents
from .schemas import Priority
from .rag_config import RagConfig, MODES as RECOMMENDATIONS
from .config import AnalysisConfig, MATCHING_MODES, MODES
from .provider import ExtractionError
from .semantic_matching import ModelLoadError


def report(result):
    meta = result.metadata
    print(f"Requirements: {meta.requirement_count} | Evidence: {meta.evidence_count} "
          f"| Unique: {meta.unique_evidence_count} | Matches: {meta.match_count}")
    print("Matching:", meta.matching_mode)
    info = meta.extraction
    if info.local:
        scope = info.local
        print(f"Taxonomy {scope.version} | local {scope.local_groups} | enriched {scope.enriched} | {scope.enrichment}")
        for statement in scope.statements:
            if statement.decision == "review":
                print(f"Review job line {statement.line}: {statement.reason}")
    print(f"Extraction: {info.requested_mode} -> {info.method} | Fallback: {info.fallback}")
    for warning in meta.warnings:
        print("Warning:", warning)
    for priority in Priority:
        print(f"\n=== {priority.value} ===")
        for group in result.results:
            if group.requirement.priority != priority:
                continue
            req = group.requirement
            print(f"{req.text} [{req.category}, {req.relationship}]")
            for source in req.sources:
                print(f"  Source ({source.priority.value}): {source.text}")
            if meta.matching_mode == "hybrid":
                print(f"  {group.outcome} - {group.explanation}")
                for member in group.members:
                    print(f"  {member.text}: {member.outcome} - {member.explanation}")
                    for q in member.constraints:
                        print(f"    {q.kind} {q.required}: {q.status} ({q.observed or 'no explicit claim'})")
                    for c in member.candidates:
                        record = result.evidence[int(c.evidence_id[1:])-1]
                        print(f"    {c.evidence_id} {c.method} cosine {c.similarity:.4f} "
                              f"{c.assessment.quality} [{record.section} {record.source_title or ''}]")
                        print(f"      {record.evidence}\n      {c.assessment.explanation}")
                continue
            if req.limitation:
                print("  " + req.limitation)
            if not group.matches:
                print("  No evidence retrieved under the current configuration.")
            for match in group.matches:
                source = f"{match.source_type} / {match.source_title}" if match.source_title else ""
                print(f"  {match.similarity_score:.4f} {match.classification} "
                      f"[{match.section}] {source}\n    {match.evidence}")


    if result.alignment:
        alignment_report(result.alignment)
    if result.recommendations:
        r = result.recommendations
        print(f"\nRecommendations {r.requested_mode} -> {r.actual_mode} | {r.provider} {r.model}")
        print(f"Requests {r.requests}, retries {r.retries}, deferrals {r.deferrals}, usage {r.usage}")
        if r.fallback:
            print("Fallback:", r.fallback_reason)
        for warning in r.warnings:
            if warning not in meta.warnings:
                print("Warning:", warning)
        for item in r.retrieval:
            print("Context:", item)
        for rec in r.recommendations:
            print(rec.id, rec.requirement_id, rec.priority, rec.title, rec.mode)
            print(rec.explanation, rec.suggested_action)
            print("Check before use:", rec.evidence_refs, rec.guidance_refs, *rec.limitations)
            if rec.suggested_bullet:
                print("Existing claim for confirmation:", rec.suggested_bullet)
        for item in r.abstentions:
            print("Abstain:", item["requirement_id"], item["reason"])


def alignment_report(score):
    def pct(value):
        return "unavailable" if value is None else f"{value:.2%}"

    print("\nEvidence-based resume-job alignment (extracted requirements only)")
    print(f"Assessable only {pct(score.assessable_alignment)} | Coverage {pct(score.coverage)} "
          f"| Bounds {pct(score.lower)} to {pct(score.upper)} | Unresolved weight {score.unresolved_weight:g}")
    print("Coverage by priority", " / ".join(f"{k} {pct(v)}" for k, v in score.coverage_by_priority.items()))
    print(score.policy_version, score.policy, "demonstrated=1 denied/insufficient=0")
    for warning in score.warnings:
        print("Warning:", warning)
    for g in score.contributions:
        print(f"{','.join(g.requirement_ids)} {g.text} ({g.weight:g}) {g.outcome} "
              f"{pct(g.lower)} to {pct(g.upper)}")
        if g.limitation:
            print(" ", g.limitation)
        for m in g.members:
            print(f"  {m.text} evidence {pct(m.evidence_score)} {m.constraint_status} "
                  f"bounds {pct(m.lower)} to {pct(m.upper)} {','.join(m.evidence_ids)}")
    print("Review items and satisfied alternatives (shared group headroom, non-additive)")
    for gap in score.gaps:
        print(f"{gap.priority.value} {gap.requirement_id} {gap.member or gap.text} "
              f"{gap.category} {pct(gap.group_headroom)} - {gap.explanation} {gap.action}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Retrieve resume evidence for job requirements.")
    parser.add_argument("--resume", required=True, type=Path)
    parser.add_argument("--job", required=True, type=Path)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--output", type=Path, help="Save JSON to a new file")
    parser.add_argument("--extraction-mode", choices=MODES, default="curated")
    parser.add_argument("--allow-external-job", action="store_true",
                        help="Authorize optional hybrid enrichment of selected job text only.")
    parser.add_argument("--matching-mode", choices=MATCHING_MODES, default="semantic")
    parser.add_argument("--scoring", action="store_true", help="Score hybrid assessments locally")
    parser.add_argument("--recommendations", choices=RECOMMENDATIONS, default="disabled")
    parser.add_argument("--allow-external-resume-context", action="store_true",
                        help="Authorize Groq to receive selected resume statements, job terms, "
                             "constraints, gap summaries, evidence quality and guidance for recommendations.")
    args = parser.parse_args(argv)
    if args.recommendations != "disabled" and not args.scoring:
        parser.error("Recommendations require --matching-mode hybrid --scoring")
    options = RagConfig(args.recommendations, args.allow_external_resume_context)
    if options.allow_external_resume_context and options.mode in ("auto", "rag"):
        print("Groq may receive selected resume statements, job requirements, constraints, "
              "gap summaries, evidence quality and guidance.", file=sys.stderr)
    if args.scoring and args.matching_mode != "hybrid":
        parser.error("--scoring requires --matching-mode hybrid")
    try:
        result = analyze_documents(args.resume, args.job,
                                   config=AnalysisConfig(extraction_mode=args.extraction_mode,
                                                         allow_external_job=args.allow_external_job,
                                                         matching_mode=args.matching_mode, scoring=args.scoring,
                                                         recommendations=options))
        if args.output or args.format == "json":
            payload = json.dumps(result.to_dict(), indent=2, allow_nan=False)
            if args.output:
                with args.output.open("x", encoding="utf-8") as stream:
                    stream.write(payload + "\n")
        if args.format == "text":
            report(result)
        elif not args.output:
            print(payload)
        return 0
    except (ExtractionError, DocumentError, ModelLoadError, AnalysisError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
    except FileExistsError:
        print("Output already exists. Choose a new file.", file=sys.stderr)
    except OSError:
        print("Cannot write output. Check path and permissions.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
