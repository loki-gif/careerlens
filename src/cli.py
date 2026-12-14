import argparse
import json
import sys
from pathlib import Path

from .analysis_service import AnalysisError, DocumentError, analyze_documents
from .schemas import Priority
from .semantic_matching import ModelLoadError


def report(result):
    meta = result.metadata
    print(f"Requirements: {meta.requirement_count} | Evidence: {meta.evidence_count} "
          f"| Unique: {meta.unique_evidence_count} | Matches: {meta.match_count}")
    for warning in meta.warnings:
        print("Warning:", warning)
    for priority in Priority:
        print(f"\n=== {priority.value} ===")
        for group in result.results:
            if group.requirement.priority != priority:
                continue
            print(group.requirement.text)
            if not group.matches:
                print("  No evidence retrieved under the current configuration.")
            for match in group.matches:
                source = f"{match.source_type} / {match.source_title}" if match.source_title else ""
                print(f"  {match.similarity_score:.4f} {match.classification} "
                      f"[{match.section}] {source}\n    {match.evidence}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Retrieve resume evidence for job requirements.")
    parser.add_argument("--resume", required=True, type=Path)
    parser.add_argument("--job", required=True, type=Path)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--output", type=Path, help="Save JSON to a new file")
    args = parser.parse_args(argv)
    try:
        result = analyze_documents(args.resume, args.job)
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
    except (DocumentError, ModelLoadError, AnalysisError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
    except FileExistsError:
        print("Output already exists. Choose a new file.", file=sys.stderr)
    except OSError:
        print("Cannot write output. Check path and permissions.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
