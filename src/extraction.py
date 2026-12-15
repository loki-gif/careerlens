from collections import Counter
import re
from time import perf_counter

from .config import MODES
from .extraction_plan import code_for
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


def extract_job(job: str, mode="curated", provider: Provider | None = None, *, budget=None):
    if not job.strip() or mode not in MODES:
        raise ValueError("Expected nonempty job text and a supported mode.")
    start = perf_counter()
    meta = Extraction(mode)
    if mode != "curated":
        provider = provider or Groq()
        meta.provider, meta.model = provider.name, provider.model
        try:
            items = dynamic(job, provider, meta.warnings, meta=meta, budget=budget)
            meta.method = "dynamic"
        except ExtractionError as exc:
            if mode == "dynamic":
                raise
            meta.fallback = True
            meta.fallback_reason = "Provider key missing" if code_for(exc)=="PROVIDER_CONFIGURATION" else code_for(exc)
            meta.warnings.append(f"Using curated fallback: {meta.fallback_reason}")
    if meta.method == "curated":
        items = curated(job)
    lines = dict(source_lines(job))
    if not meta.sections:
        meta.sections = dict.fromkeys(lines, "local")
    meta.sections = {str(k):v for k,v in meta.sections.items()}
    covered = {s.start for r in items for s in r.sources}
    meta.uncovered_lines = [i for i,s in lines.items() if s.start not in covered
                            and not s.text.endswith(":")
                            and not (i == 1 and re.search(r"\b(?:engineer|analyst|developer|scientist)$",s.text,re.I)
                                     and len(lines)>1)]
    meta.accepted = len(items)
    meta.inadequate = (not items or all(r.category in ("SOFT_SKILL","OTHER") for r in items)
                       or (len(meta.uncovered_lines)>=6 and len(items)<=2))
    if meta.method == "dynamic" and meta.status != "PARTIAL_EXTRACTION" and meta.uncovered_lines:
        meta.status = "REVIEW_RECOMMENDED"
    meta.by_priority = dict(Counter(r.priority.value for r in items))
    meta.by_category = dict(Counter(r.category for r in items))
    meta.elapsed_ms = round((perf_counter() - start) * 1000, 3)
    return items, meta
