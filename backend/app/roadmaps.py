"""Analysis-owned local plans, with compare-and-swap writes."""
from secrets import token_urlsafe

from fastapi import APIRouter, Request, Response
from pydantic import Field, StrictInt

from src.learning import catalog
from src.roadmap import GRAPH, KB, POLICY, Plan, Preferences, Progress, Record, Update, generate, progress
from .contracts import Versioned
from .errors import Failure

router = APIRouter(prefix="/analyses/{analysis_id}/roadmap")


class Expected(Record):
    analysis_id: str = Field(min_length=1, max_length=80)
    revision: StrictInt = Field(ge=0)
    plan_id: str | None = Field(max_length=80)
    version: StrictInt = Field(ge=0)


class PlanRequest(Expected):
    preferences: Preferences


class TaskRequest(Expected):
    change: Update


class RoadmapView(Versioned):
    analysis_id: str
    revision: int
    plan_id: str | None
    version: int
    stale: bool
    plan: Plan | None
    progress: Progress | None


def snapshot(entry):
    plan = entry.plan
    revision = entry.view.review.revision
    stale = bool(plan and (plan.revision, plan.policy, plan.knowledge, plan.graph) != (revision, POLICY, KB, GRAPH))
    return RoadmapView(analysis_id=entry.view.analysis_id, revision=revision,
                       plan_id=plan.id if plan else None, version=plan.version if plan else 0,
                       stale=stale, plan=None if stale else plan,
                       progress=progress(plan) if plan and not stale else None)


def check(entry, body):
    current = snapshot(entry)
    if any(getattr(body, k) != getattr(current, k) for k in Expected.model_fields):
        raise Failure(409, "PLAN_CHANGED", "Reload the analysis and current plan before saving.")
    return current


@router.get("")
def read(analysis_id: str, request: Request) -> RoadmapView:
    return snapshot(request.app.state.store.get(analysis_id))


@router.post("")
def create(analysis_id: str, body: PlanRequest, request: Request) -> RoadmapView:
    store = request.app.state.store
    entry = store.get(analysis_id)
    current = check(entry, body)
    try:
        limits = store.settings
        if (body.preferences.weeks > limits.roadmap_weeks or body.preferences.hours > limits.roadmap_hours
                or len(catalog().nodes) > limits.roadmap_nodes):
            raise ValueError("Deployment capacity")
        plan = generate(entry.result, current.revision, body.preferences, token_urlsafe(18))
        if (len(plan.tasks) > limits.roadmap_tasks or len(plan.resources) > limits.roadmap_resources
                or len(plan.goals) > limits.roadmap_goals):
            raise ValueError("Deployment capacity")
    except ValueError as exc:
        raise Failure(422, "PLAN_SCOPE", "Check selections, materials and objective limits.") from exc
    if current.plan:
        # Copy only unchanged exercises on the same revision, including split and prerequisites.
        for task in plan.tasks:
            for previous in current.plan.tasks:
                if (task.milestone != "portfolio" and task.milestone == previous.milestone
                        and task.requirements == previous.requirements and task.session == previous.session
                        and plan.assumed == current.plan.assumed):
                    task.status, task.studied, task.note = previous.status, previous.studied, previous.note
                    break
    return snapshot(store.save_plan(entry, plan))


@router.patch("/tasks/{task_id}")
def update(analysis_id: str, task_id: str, body: TaskRequest, request: Request) -> RoadmapView:
    store = request.app.state.store
    entry = store.get(analysis_id)
    current = check(entry, body)
    if not current.plan:
        raise Failure(409, "STALE_PLAN", "Generate a plan for this revision first.")
    if len(body.change.note) > store.settings.roadmap_note:
        raise Failure(422, "NOTE_LIMIT", "Shorten your study note.")
    plan = current.plan.model_copy(deep=True)
    for t in plan.tasks:
        if t.id == task_id:
            t.status, t.studied, t.note = body.change.status, body.change.studied, body.change.note
            plan.version += 1
            return snapshot(store.save_plan(entry, plan))
    raise Failure(404, "TASK_NOT_FOUND", "Task unavailable in this plan.")


@router.get("/export")
def export_plan(analysis_id: str, request: Request, response: Response,
                plan_id: str, revision: int, version: int) -> RoadmapView:
    current = read(analysis_id, request)
    if not current.plan or (plan_id, revision, version) != (current.plan_id, current.revision, current.version):
        raise Failure(409, "STALE_PLAN", "Refresh before exporting.")
    response.headers["Content-Disposition"] = 'attachment; filename="roadmap.json"'
    return current
