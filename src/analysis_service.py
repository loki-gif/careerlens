from pathlib import Path

from .config import AnalysisConfig, DEFAULT_CONFIG
from .extract_text import DocumentError, extract_text
from .requirement_extraction import extract_requirements
from .schemas import (
    AnalysisMetadata, AnalysisResult, JobRequirement, Priority,
    RequirementResult, ResumeEvidence, SemanticMatch,
)
from .semantic_matching import ModelLoadError, SemanticMatcher
from .structured_evidence import extract_structured_evidence
from .text_cleaning import clean_text


class AnalysisError(RuntimeError):
    """Processing failed after input validation."""


def _read(path, label):
    try:
        return extract_text(path)
    except FileNotFoundError as exc:
        raise DocumentError(f"{label} file not found.") from exc
    except UnicodeError as exc:
        raise DocumentError(f"{label} must use UTF-8 for TXT.") from exc
    except DocumentError as exc:
        raise DocumentError(f"{label}: {exc}") from exc
    except Exception as exc:
        raise DocumentError(f"Cannot read {label}. Check format and permissions.") from exc


def analyze_documents(resume_path: str | Path, job_description_path: str | Path,
                      *, config: AnalysisConfig = DEFAULT_CONFIG, model=None) -> AnalysisResult:
    return analyze_texts(_read(resume_path, "Resume"), _read(job_description_path, "Job"),
                         config=config, model=model)


def analyze_texts(resume_text: str, job_description_text: str, *,
                  config: AnalysisConfig = DEFAULT_CONFIG, model=None) -> AnalysisResult:
    """An injected encoder must implement encode(list[str]) and match config.model_name."""
    for label, value in (("Resume", resume_text), ("Job", job_description_text)):
        if not isinstance(value, str) or not value.strip():
            raise DocumentError(f"{label} requires nonempty text.")
    if not isinstance(config, AnalysisConfig):
        raise ValueError("Expected an AnalysisConfig.")

    stage = "requirement extraction"
    try:
        # extract_requirements cleans its own input.
        groups = extract_requirements(job_description_text)
        requirements = []
        for priority, skills in zip(Priority, groups, strict=True):
            for skill in skills:
                requirements.append(JobRequirement(f"R{len(requirements)+1}", skill, priority))

        stage = "resume evidence extraction"
        records = extract_structured_evidence(clean_text(resume_text))
        unique = {ResumeEvidence(**item): item for item in records}
        warnings = []
        if not requirements:
            warnings.append("No recognized job requirements.")
        if not unique:
            warnings.append("No structured resume evidence.")

        stage = "semantic matching"
        groups = [RequirementResult(req, []) for req in requirements]
        if requirements and unique:
            matcher = SemanticMatcher(config=config, model=model)
            rows = matcher.calculate_similarity(
                [req.text for req in requirements], list(unique.values())
            )
            for group, row in zip(groups, rows, strict=True):
                group.matches = [SemanticMatch(**item) for item in row["matches"]]

        metadata = AnalysisMetadata(config, len(groups), len(records), len(unique),
                                    sum(len(g.matches) for g in groups), warnings)
        return AnalysisResult(groups, list(unique), metadata)
    except ModelLoadError:
        raise
    except Exception as exc:
        raise AnalysisError(f"Analysis failed during {stage}.") from exc
