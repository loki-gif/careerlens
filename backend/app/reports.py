"""Whitelisted projections of the active store entry. Never accept report content."""
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import Field, StrictBool, StrictInt

from src.learning import Record
from .errors import Failure
from .pdf_layout import Document, LOCK, NAVY, BOLD
from .roadmaps import Expected, check

router = APIRouter(prefix="/analyses/{analysis_id}/reports")
PDF = {200: {"content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}}}}


class AlignmentOptions(Record):
    analysis_id: str = Field(min_length=1, max_length=80)
    revision: StrictInt = Field(ge=0)
    evidence: StrictBool = False
    sources: StrictBool = False
    advice: StrictBool = False


class RoadmapOptions(Expected):
    exercises: StrictBool = True
    notes: StrictBool = False


def label(value):
    return str(value).replace("_", " ").capitalize()


def pct(value):
    return "Unavailable" if value is None else f"{100*value:.2f}%"


def references(ids):
    return ", ".join(ids) or "None"


def alignment(d, entry, opts):
    a = entry.view
    score = a.alignment
    d.text("Job comparison  /  "+str(len(a.results))+" active requirements")
    d.metrics([("Assessable alignment",pct(score.assessable_alignment)), ("Coverage",pct(score.coverage)),
               ("Lower bound",pct(score.lower)), ("Upper bound",pct(score.upper))])
    d.text("Alignment counts only assessed requirement weight. Coverage shows the share assessed. "
           "Bounds model zero or full credit for unresolved groups. Extraction completeness is unknown.")
    d.need(175)
    d.section("Requirement overview")
    d.text(f"{score.requirement_count} scoring groups. Duplicates may share a group.")
    d.outcomes(score.contributions)
    d.section("Requirement assessment")
    if not a.results:
        d.text("No active requirements. Review the job description.")
    linked = {}
    for row in a.results:
        r = row.requirement
        d.item(f"{r.id}   {r.text}")
        review = next((i.status for i in a.review.items if i.current.id == r.id), "UNREVIEWED")
        d.text(f"{label(r.priority.value)} / {label(row.outcome)} / {label(r.relationship)} / {label(review)}")
        if opts.sources:
            for source in dict.fromkeys([s.text for s in r.sources] or [r.source_text]):
                if source:
                    d.text("Job source · "+source)
        for m in row.members:
            d.text(f"{m.text} · {label(m.evidence_quality)}. {m.explanation}")
            for q in m.constraints:
                d.text(f"{label(q.kind)} · {q.required} · {label(q.status)} · observed {q.observed or 'unknown'}")
            if m.candidates:
                d.text("References · " + " / ".join(f"{c.evidence_id} {label(c.method)} ({label(c.assessment.quality)})"
                                                     for c in m.candidates))
            for c in m.candidates:
                linked.setdefault(c.evidence_id, set()).add(r.id)
    d.section("Evidence and strengths")
    strengths = [g.text for g in score.contributions if g.outcome=="SUPPORTED"]
    d.text("Supported groups · "+"; ".join(strengths) if strengths else "No fully supported groups.")
    d.text("Related tools and similar wording alone do not demonstrate hands-on experience.")
    if opts.evidence:
        for rec in a.evidence:
            s = rec.statement
            if rec.evidence_id in linked:
                d.item(f"{rec.evidence_id}   {s.source_title or label(s.section)}")
                d.text(f"{label(s.section)} · {references(sorted(linked[rec.evidence_id]))} · {s.evidence}")
    else:
        d.text("Evidence statements and source titles omitted by request.")
    d.section("Gaps and next actions")
    gaps = [g for g in score.gaps if g.category!="ALTERNATIVE_SATISFIED"]
    if not gaps:
        d.text("No review gaps returned.")
    for g in gaps:
        d.item(f"{g.requirement_id}   {g.member or g.text} · {label(g.category)}")
        d.text(g.explanation+" "+g.action)
    d.section("Recommendations")
    report = a.recommendations
    if not report:
        d.text("No recommendations generated for this revision.")
    elif not opts.advice:
        d.text("Recommendation details omitted by request.")
    else:
        if report.revision != opts.revision or report.analysis_id != opts.analysis_id:
            raise Failure(409,"STALE_ADVICE","Refresh recommendations before exporting.")
        eligible = [v for v in report.recommendations if v.validation in ("VALIDATED","GUIDANCE_ONLY")
                    and v.requirement_id in {r.requirement.id for r in a.results}
                    and set(v.evidence_refs) <= {r.evidence_id for r in a.evidence}
                    and set(v.guidance_refs) <= report.guidance_sources.keys()]
        d.text(f"{len(eligible)} current suggestions · {report.actual_mode}. Verify before use.")
        for v in eligible:
            d.item(f"{v.requirement_id}   {v.title}")
            d.text(v.explanation+" "+v.suggested_action)
            d.text("Evidence · "+references(v.evidence_refs)+"   Guidance · "+references(v.guidance_refs))
            for limitation in v.limitations:
                d.text(limitation)
    d.section("Method and limitations")
    method = a.metadata.extraction.method if a.metadata.extraction else "unknown"
    d.text(f"{method} extraction · {a.metadata.matching_mode} matching · {score.policy_version}. "
           "Local rules identify skills in local mode. Hybrid retrieval compares wording and semantic similarity. "
           "Review edits change the scope, never the evidence. Missing evidence does not prove a missing skill. "
           "Alignment is not a hiring probability or an ATS prediction.")


def roadmap(d, entry, opts):
    view = check(entry, opts)
    plan, p = view.plan, view.progress
    if not plan:
        raise Failure(409, "STALE_PLAN", "Generate a current roadmap before exporting.")
    pref = plan.preferences
    d.text(f"{pref.role or 'Career development'} · Created {entry.plan_date} · {pref.weeks} weeks · {pref.hours} h/week")
    d.metrics([("Planned", f"{p.planned} h"), ("Complete", f"{p.percent}%"),
               ("Remaining", p.remaining), ("Studied", f"{p.studied} h")])
    d.text(f"Progress · {p.completed} completed session{'s' if p.completed!=1 else ''} · {p.milestones} completed milestones. Self-reported.")
    d.section("Learning priorities and manual review")
    if not plan.goals:
        d.text("No development objectives returned.")
    for g in plan.goals:
        if g.disposition != "defer":
            d.need(102)
            d.item(f"{g.skill} · {label(g.priority)} · {label(g.disposition)}")
            d.text(f"{label(g.kind)}. {g.reason}")
            d.text(f"Requirements · {references(g.requirements)}   Evidence · {references(g.evidence)}")
    d.need(242)
    d.section("Weekly schedule")
    resources = {r.id:r for r in plan.resources}
    for week in range(1, pref.weeks+1):
        tasks = [t for t in plan.tasks if t.week == week]
        d.need(min(200,54+len(tasks)*20))
        d.item(f"Week {week}   /   {sum(t.hours for t in tasks)} of {pref.hours} h")
        if not tasks:
            d.text("Open for review.")
        for t in tasks:
            r = resources[t.milestone]
            d.text(f"{t.id} · {r.title} · {t.hours} h · {label(t.status)} · {references(t.requirements)}")
            if opts.notes and t.note:
                d.text("Note · "+t.note)
    if opts.exercises and plan.resources:
        d.section("Practical exercises and portfolio")
        for r in plan.resources:
            d.need(128)
            d.item(f"{r.title} · {r.hours} h")
            d.text(f"{r.id} · {r.provenance}. Prerequisites · "+references(
                [resources[k].title if k in resources else k+" (background)" for k in r.requires]))
            d.text(r.instructions)
            d.text("Deliverable · "+r.deliverable)
            d.text("Check · "+r.check)
    d.section("Deferred objectives")
    deferred = [g for g in plan.goals if g.disposition=="defer"]
    if not deferred:
        d.text("None deferred.")
    for g in deferred:
        d.text(f"{g.skill} · {label(g.priority)} · {references(g.requirements)}. {g.reason}")
    d.section("Limitations")
    d.text(f"{plan.policy} · {plan.knowledge} · {plan.graph}. Effort is approximate. "
           "Completion is self-reported and cannot guarantee mastery or employment. "
           "The plan reflects the requirement revision in the page header. Downloads remain on your device.")


def render(store, key, opts, kind: Literal["alignment","roadmap"]):
    entry = store.get(key)
    if opts.analysis_id != key or opts.revision != entry.view.review.revision:
        raise Failure(409,"ANALYSIS_CHANGED","Refresh the current revision before downloading.")
    title, project = (("Resume and Job Alignment Report", alignment) if kind=="alignment"
                      else ("Personalized Learning Roadmap Report", roadmap))
    try:
        with LOCK:
            date = datetime.now(timezone.utc).date()
            doc = Document(title, f"{date} UTC   /   Revision {opts.revision}")
            doc.text(title, 20, NAVY, BOLD)
            project(doc, entry, opts)
            data = doc.finish()
    except Failure:
        raise
    except Exception as exc:
        raise Failure(500,"REPORT_FAILED","Cannot prepare this PDF. Try fewer details or use JSON export.") from exc
    if store.get(key) is not entry:
        raise Failure(409,"ANALYSIS_CHANGED","Analysis changed during export. Refresh and try again.")
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="CareerLens-{kind}.pdf"'})


@router.post("/alignment", response_class=Response, responses=PDF)
def alignment_pdf(analysis_id: str, body: AlignmentOptions, request: Request):
    return render(request.app.state.store, analysis_id, body, "alignment")


@router.post("/roadmap", response_class=Response, responses=PDF)
def roadmap_pdf(analysis_id: str, body: RoadmapOptions, request: Request):
    return render(request.app.state.store, analysis_id, body, "roadmap")
