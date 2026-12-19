"""Recalculate in isolation, then compare and swap the complete analysis."""
from dataclasses import replace

from src.hybrid_matching import hybrid_match
from src.scoring import score_analysis
from src.rag_config import RagConfig
from src.recommendation_retrieval import select
from .errors import Failure
from .review import active, propose


def calculate(previous, requirements, model):
    # Keep administrative conditions subject to the local manual-review safeguard.
    inputs = [replace(r, method="local_rule") if r.category == "OTHER"
              and r.method.startswith("user_") else r for r in requirements]
    meta = previous.metadata
    groups = hybrid_match(inputs, previous.evidence, meta.config, model)
    groups = [replace(g, requirement=r) for g, r in zip(groups, requirements, strict=True)]
    matches = sum(len(g.matches) + sum(len(m.candidates) for m in g.members) for g in groups)
    warnings = [w for w in meta.warnings if w not in ("No recognized job requirements.",
                "No active requirements. Alignment is unavailable.")]
    if not groups:
        warnings.append("No active requirements. Alignment is unavailable.")
    result = replace(previous, results=groups, recommendations=None, alignment=None,
                     metadata=replace(meta, requirement_count=len(groups), match_count=matches,
                                      warnings=warnings))
    result.alignment = score_analysis(result)
    return result


def apply_revision(state, entry, draft):
    review = propose(entry, draft)
    try:
        result = (calculate(entry.result, active(review.items), state.model)
                  if review.history[-1].recalculated else replace(entry.result, recommendations=None))
        review = review.model_copy(update={"recommendation_targets": len(select(result, RagConfig()))})
        view = entry.view.model_copy(update=dict(review=review, recommendations=None,
            scope="Alignment covers active requirements. Extraction metadata describes revision zero.",
            results=result.results, alignment=result.alignment, metadata=result.metadata))
    except Exception:
        raise Failure(503, "RECALCULATION_FAILED", "Could not recalculate. Previous revision retained.", True) from None
    return state.store.publish(entry, result, view)
