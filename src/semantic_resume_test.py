"""Run the original sample via the shared CLI."""
if __name__ == "__main__":
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    if not __package__:
        sys.path.insert(0, str(root))
    from src.cli import main

    sys.exit(main(["--resume", str(root / "data/sample_resumes/ai_ml.pdf"),
                   "--job", str(root / "data/sample_job_descriptions/sample_job.txt")]))
