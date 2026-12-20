"""Run with one loopback Uvicorn worker. No authentication or shared persistence."""
import asyncio
from contextlib import asynccontextmanager
from dataclasses import replace
import logging
from secrets import token_bytes
from time import monotonic

from fastapi import Query, APIRouter, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from src import taxonomy
from src.analysis_service import analyze_texts
from src.config import AnalysisConfig, MODES, MODEL_NAME, SUPPORTED_EXTENSIONS
from src.knowledge_base import load
from src.provider import ExtractionError, Groq
from src.rag_config import MODES as RAG_MODES
from src.semantic_matching import ModelLoadError

from . import contracts as api
from .documents import checked_text, document
from .errors import Boundary, Failure, problem
from .recommendations import configured, generate, model_id, preview, provider_failure
from .settings import APP_VERSION, Settings
from .store import Store
from .review import Draft, Review, propose, suggestions
from .recalculation import apply_revision
from . import roadmaps, reports

ERRORS = {code: {"model": api.Problem} for code in (400, 403, 404, 408, 409, 413, 415, 422, 429, 500, 502, 503, 504)}
router = APIRouter(prefix="/api/v1", responses=ERRORS)
router.include_router(roadmaps.router)
router.include_router(reports.router)


@router.get("/configuration")
def configuration(request: Request) -> api.Configuration:
    settings = request.app.state.settings
    try:
        taxonomy.load()
        version = taxonomy.VERSION
    except taxonomy.TaxonomyError:
        version = None
    return api.Configuration(taxonomy_version=version, taxonomy_available=bool(version),
                             enrichment_available=bool(version and configured()),
                             supported_formats=list(SUPPORTED_EXTENSIONS), max_file_bytes=settings.file_bytes,
                             max_resume_chars=settings.resume_chars, max_job_chars=settings.job_chars,
                             ttl_seconds=settings.ttl_seconds, extraction_modes=list(MODES),
                             recommendation_modes=[m for m in RAG_MODES if m != "disabled"],
                             external_extraction_configured=configured(),
                             extraction_model=model_id(Groq().model) if configured() else None,
                             strict_schema_support=("documented" if configured() and Groq().model in
                                 ("openai/gpt-oss-20b", "openai/gpt-oss-120b") else "unverified"),
                             external_recommendations_configured=configured(),
                             scoring_policy="evidence-alignment/v1", embedding_model=MODEL_NAME,
                             privacy="Local by default. Authorize job processing separately. Preview and "
                                     "explicitly authorize external resume context on each request.")


def create_analysis(state, form, options):
    settings = state.settings
    requested = options.extraction_mode
    authorized = options.allow_external_job == "true"
    if requested == "dynamic" and not authorized:
        raise Failure(403, "JOB_CONSENT_REQUIRED", "Authorize external job processing or choose curated.")
    external = authorized and requested in ("dynamic", "auto", "hybrid")
    if requested == "dynamic" and not configured():
        raise Failure(503, "PROVIDER_CONFIGURATION", "External extraction unavailable.")
    resume = document(form.get("resume"), settings.resume_chars, settings)
    if ("job_text" in form) == ("job_file" in form):
        raise Failure(422, "JOB_INPUT", "Provide exactly one of job_text and job_file.")
    if "job_file" in form:
        job = document(form["job_file"], settings.job_chars, settings)
    elif isinstance(form["job_text"], str):
        job = checked_text(form["job_text"], settings.job_chars)
    else:
        raise Failure(422, "JOB_INPUT", "Use a text field for job_text.")
    config = AnalysisConfig(matching_mode="hybrid", scoring=True,
                            allow_external_job=external,
                            extraction_mode=requested if external or requested in ("local", "hybrid") else "curated")
    provider = Groq() if external else None
    if provider:
        model_id(provider.model)
    result = analyze_texts(resume, job, config=config, model=state.model, provider=provider)
    if requested == "auto" and not authorized:
        note = "External job processing not authorized. Used curated extraction."
        info = result.metadata.extraction
        result.metadata.extraction = replace(info, requested_mode="auto", fallback=True, fallback_reason=note,
                                             warnings=[*info.warnings, note])
        result.metadata.warnings.append(note)
    return state.store.create(result, job)


UPLOAD = {"type": "object", "required": ["resume"], "additionalProperties": False,
          "properties": {"resume": {"type": "string", "format": "binary"},
                         "job_file": {"type": "string", "format": "binary"},
                         "job_text": {"type": "string"}, **api.UploadOptions.model_json_schema()["properties"]}}


@router.post("/analyses", status_code=201, openapi_extra={"requestBody": {
    "required": True, "content": {"multipart/form-data": {"schema": UPLOAD}}}})
async def create(request: Request) -> api.Analysis:
    """Upload a resume and exactly one job_text or job_file. External extraction requires job consent."""
    if request.headers.get("content-type", "").split(";")[0].lower() != "multipart/form-data":
        raise Failure(415, "MULTIPART_REQUIRED", "Use multipart/form-data.")
    state = request.app.state
    try:
        form = await request.form(max_files=2, max_fields=4, max_part_size=4*state.settings.job_chars)
    except Exception:
        raise Failure(400, "INVALID_MULTIPART", "Check multipart fields and size limits.") from None
    try:
        if len(form.multi_items()) != len(form):
            raise Failure(422, "DUPLICATE_INPUT", "Send each field once.")
        try:
            options = api.UploadOptions(**{k: v for k, v in form.items()
                                          if k not in ("resume", "job_text", "job_file")})
        except ValidationError:
            raise Failure(422, "INVALID_OPTIONS", "Check extraction mode and authorization.") from None
        view = await run_in_threadpool(create_analysis, state, form, options)
    finally:
        await form.close()
    request.scope["metrics"] = dict(extraction=view.metadata.extraction.method,
                                    requirements=len(view.results), evidence=len(view.evidence))
    return view


@router.get("/analyses/{analysis_id}")
def get_analysis(analysis_id: str, request: Request) -> api.Analysis:
    return request.app.state.store.get(analysis_id).view


@router.get("/taxonomy/search")
def search(q: str = Query(min_length=1, max_length=180)) -> api.Suggestions:
    return api.Suggestions(items=suggestions(q))


@router.get("/analyses/{analysis_id}/requirements")
def requirements(analysis_id: str, request: Request) -> Review:
    return request.app.state.store.get(analysis_id).view.review


@router.post("/analyses/{analysis_id}/requirements/validate")
def validate(analysis_id: str, body: Draft, request: Request) -> Review:
    return propose(request.app.state.store.get(analysis_id), body)


@router.post("/analyses/{analysis_id}/requirements/revise")
def revise(analysis_id: str, body: Draft, request: Request) -> api.Analysis:
    state = request.app.state
    return apply_revision(state, state.store.get(analysis_id), body)


@router.delete("/analyses/{analysis_id}", status_code=204)
def delete(analysis_id: str, request: Request):
    request.app.state.store.delete(analysis_id)
    return Response(status_code=204)


@router.get("/analyses/{analysis_id}/export")
def export(analysis_id: str, request: Request, response: Response, revision: int | None = Query(None, ge=0)) -> api.Analysis:
    view = get_analysis(analysis_id, request)
    if revision is not None and revision != view.review.revision:
        raise Failure(409, "ANALYSIS_CHANGED", "Refresh the current revision before downloading.")
    response.headers["Content-Disposition"] = 'attachment; filename="CareerLens-analysis.json"'
    return view


@router.get("/analyses/{analysis_id}/evidence/{evidence_id}")
def evidence(analysis_id: str, evidence_id: str, request: Request) -> api.EvidenceView:
    view = get_analysis(analysis_id, request)
    record = next((e for e in view.evidence if e.evidence_id == evidence_id), None)
    if not record:
        raise Failure(404, "EVIDENCE_NOT_FOUND", "No such evidence in this analysis.")
    links = [api.Link(requirement_id=r.requirement.id, member=m.text, assessment=c.assessment,
                      constraints=m.constraints) for r in view.results for m in r.members
             for c in m.candidates if c.evidence_id == evidence_id]
    return api.EvidenceView(analysis_id=analysis_id, evidence_id=evidence_id, statement=record.statement, links=links)


@router.get("/guidance/{guidance_id}")
def guidance(guidance_id: str) -> api.Guidance:
    for chunk in load()[0]:
        if chunk.id == guidance_id:
            return api.Guidance(guidance=chunk)
    raise Failure(404, "GUIDANCE_NOT_FOUND", "Unknown guidance ID.")


@router.post("/analyses/{analysis_id}/recommendations/preview", response_model_exclude_none=True)
def disclosure(analysis_id: str, request: Request) -> api.Preview:
    """Inspect selected context locally. No provider request or retained recommendation."""
    state = request.app.state
    return preview(state, state.store.get(analysis_id))[0]


@router.post("/analyses/{analysis_id}/recommendations")
def recommendations(analysis_id: str, body: api.Generate, request: Request) -> api.Recommendations:
    state = request.app.state
    report = generate(state, state.store.get(analysis_id), body)
    request.scope["metrics"] = dict(generation=report.actual_mode, provider_requests=report.requests)
    return report


@asynccontextmanager
async def lifespan(app):
    async def cleanup():
        while True:
            await asyncio.sleep(min(app.state.settings.ttl_seconds, 30))
            app.state.store.purge()

    async with asyncio.TaskGroup() as tasks:
        task = tasks.create_task(cleanup())
        try:
            yield
        finally:
            task.cancel()
            app.state.store.clear()


def create_app(settings=None, *, model=None, clock=monotonic):
    settings = settings or Settings.configured()
    application = FastAPI(title="CareerLens local API", version=APP_VERSION, lifespan=lifespan)
    application.state.settings = settings
    application.state.model = model
    application.state.secret = token_bytes(32)
    application.state.store = Store(settings, clock)
    # Suppress client-supplied URLs and document parser diagnostics, even on malformed input.
    for name in ("uvicorn.access", "pypdf", "python_multipart", "multipart"):
        log = logging.getLogger(name)
        log.handlers = [logging.NullHandler()]
        log.propagate = False
    operational = logging.getLogger("career_api")
    if not operational.handlers:
        operational.addHandler(logging.StreamHandler())
    operational.setLevel(logging.INFO)
    application.add_middleware(CORSMiddleware, allow_origins=list(settings.origins), allow_credentials=False,
                               allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Content-Type"],
                               expose_headers=["X-Request-ID", "Content-Disposition"])
    application.add_middleware(Boundary, settings=settings)

    @application.get("/health")
    async def health() -> api.Health:
        return api.Health(application_version=APP_VERSION)

    @application.exception_handler(Failure)
    async def failure(request, exc):
        return problem(request.scope, exc)

    @application.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return problem(request.scope, Failure(422, "INVALID_REQUEST", "Check the request fields."))

    @application.exception_handler(HTTPException)
    async def http_error(request, exc):
        return problem(request.scope, Failure(exc.status_code, "HTTP_ERROR", "Check request path and method."))

    @application.exception_handler(ExtractionError)
    async def provider(request, exc):
        return problem(request.scope, provider_failure(exc))

    @application.exception_handler(ModelLoadError)
    async def model_error(request, exc):
        return problem(request.scope, Failure(503, "MODEL_UNAVAILABLE", "Check local model availability.", True))

    application.include_router(router)
    return application


app = create_app()
