from pathlib import Path

from .config import AnalysisConfig, DEFAULT_CONFIG
from .extract_text import DocumentError, extract_text
from .extraction import extract_job
from .hybrid_matching import hybrid_match
from .provider import ExtractionError
from .schemas import (
    AnalysisMetadata, AnalysisResult,
    RequirementResult, ResumeEvidence, SemanticMatch,
)
from .rag_service import recommend
from .recommendation_retrieval import extraction_scope
from .scoring import score_analysis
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
                      *, config: AnalysisConfig = DEFAULT_CONFIG, model=None, provider=None, generator=None) -> AnalysisResult:
    return analyze_texts(_read(resume_path, "Resume"), _read(job_description_path, "Job"),
                         config=config, model=model, provider=provider, generator=generator)


def analyze_texts(resume_text: str, job_description_text: str, *,
                  config: AnalysisConfig = DEFAULT_CONFIG, model=None, provider=None, generator=None) -> AnalysisResult:
    """An injected encoder must implement encode(list[str]) and match config.model_name."""
    for label, value in (("Resume", resume_text), ("Job", job_description_text)):
        if not isinstance(value, str) or not value.strip():
            raise DocumentError(f"{label} requires nonempty text.")
    if not isinstance(config, AnalysisConfig):
        raise ValueError("Expected an AnalysisConfig.")

    stage = "requirement extraction"
    try:
        requirements, extraction = extract_job(job_description_text, config.extraction_mode, provider,
                                               allow_external_job=config.allow_external_job)

        stage = "resume evidence extraction"
        hybrid = config.matching_mode == "hybrid"
        records = extract_structured_evidence(clean_text(resume_text), include_short=hybrid)
        unique = {ResumeEvidence(**item): item for item in records}
        if config.scoring:
            extraction_scope(job_description_text, requirements, extraction)
        warnings = list(extraction.warnings)
        if not requirements:
            warnings.append("No recognized job requirements.")
        if not unique:
            warnings.append("No structured resume evidence.")

        stage = "semantic matching"
        groups = [RequirementResult(req, []) for req in requirements]
        if hybrid:
            stage = "hybrid matching"
            groups = hybrid_match(requirements, list(unique), config, model)
        elif requirements and unique:
            matcher = SemanticMatcher(config=config, model=model)
            rows = matcher.calculate_similarity(
                [req.text for req in requirements], list(unique.values())
            )
            for group, row in zip(groups, rows, strict=True):
                group.matches = [SemanticMatch(**item) for item in row["matches"]]

        count = sum(len(g.matches) + sum(len(m.candidates) for m in g.members) for g in groups)
        metadata = AnalysisMetadata(config, len(groups), len(records), len(unique),
                                    count, warnings, extraction, config.matching_mode)
        result = AnalysisResult(groups, list(unique), metadata)
        if config.scoring:
            stage = "alignment scoring"
            result.alignment = score_analysis(result)
            stage = "recommendations"
            result.recommendations = recommend(result, model=model, generator=generator)
        return result
    except (ModelLoadError, ExtractionError):
        raise
    except Exception as exc:
        raise AnalysisError(f"Analysis failed during {stage}.") from exc
