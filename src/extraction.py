from collections import Counter
import re
from time import perf_counter

from .config import MODES
from .dynamic_requirement_extraction import dynamic, source_lines
from .provider import ExtractionError, Groq, Provider
from .requirement_extraction import extract_requirements
from .schemas import Extraction, JobRequirement, Priority


def curated(job):
    lines = [s for _, s in source_lines(job, filtered=False)]
    result = []
    for priority, skills in zip(Priority, extract_requirements(job), strict=True):
        for skill in skills:
            pattern = r"\b" + skill.replace(" ", r"[\s–—-]+") + r"\b"
            sources = tuple(s for s in lines if re.search(pattern, s.text, re.I))
            category = "TECHNICAL_SKILL"
            if skill in ("communication", "problem solving"):
                category = "SOFT_SKILL"
            elif skill in ("excel", "tableau", "power bi"):
                category = "TOOL_OR_PLATFORM"
            result.append(JobRequirement(
                f"R{len(result)+1}", skill, priority, sources[0].text if sources else None,
                category, skills=(skill,), sources=sources))
    return result


def extract_job(job: str, mode="curated", provider: Provider | None = None):
    if not job.strip() or mode not in MODES:
        raise ValueError("Expected nonempty job text and a supported mode.")
    start = perf_counter()
    meta = Extraction(mode)
    if mode != "curated":
        provider = provider or Groq()
        meta.provider, meta.model = provider.name, provider.model
        try:
            items = dynamic(job, provider, meta.warnings)
            meta.method = "dynamic"
        except ExtractionError as exc:
            if mode == "dynamic":
                raise
            meta.fallback = True
            meta.fallback_reason = str(exc)
            meta.warnings.append(f"Using curated fallback: {exc}")
    if meta.method == "curated":
        items = curated(job)
    meta.by_priority = dict(Counter(r.priority.value for r in items))
    meta.by_category = dict(Counter(r.category for r in items))
    meta.elapsed_ms = round((perf_counter() - start) * 1000, 3)
    return items, meta
