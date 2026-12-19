"""Local, revision-scoped roadmap. No changes to scoring or candidate claims."""
from hashlib import sha256
from typing import Literal
from pydantic import Field, StrictInt, field_validator, model_validator

from .learning import ADVANCED, BACKGROUND, GRAPH, KB, Lesson, Record, catalog
from .taxonomy import norm

POLICY = "career-roadmap/v1"
MAX_OBJECTIVES, MAX_TASKS, MAX_RESOURCES = 48, 96, 48
MAX_BYTES, MAX_NOTE, MAX_HOURS = 512000, 400, 20
Status = Literal["NOT_STARTED", "IN_PROGRESS", "COMPLETED", "SKIPPED", "DEFERRED"]
Choice = Literal["know", "strengthen", "begin", "defer", "prefer"]
PRIORITY = {"REQUIRED": 0, "UNSPECIFIED": 1, "PREFERRED": 2}


class Preferences(Record):
    weeks: Literal[2, 4, 8, 12] = 4
    hours: StrictInt = Field(default=5, ge=1, le=MAX_HOURS)
    @field_validator("weeks", mode="before")
    @classmethod
    def integer_duration(cls, value):
        if type(value) is not int:
            raise ValueError("Whole weeks only")
        return value

    @field_validator("choices")
    @classmethod
    def ordered(cls, value):
        return dict(sorted(value.items()))

    level: Literal["unsure", "beginner", "intermediate", "experienced"] = "unsure"
    format: Literal["practice", "project"] = "project"
    role: str = Field(default="", max_length=80)
    choices: dict[str, Choice] = Field(default_factory=dict, max_length=MAX_OBJECTIVES)


class Goal(Record):
    skill: str
    requirements: list[str]
    evidence: list[str]
    priority: str
    kind: str
    reason: str
    lesson: str | None
    disposition: Literal["schedule", "review", "defer"] = "schedule"


class Update(Record):
    status: Status
    studied: StrictInt = Field(ge=0, le=999)
    note: str = Field(max_length=MAX_NOTE)


class SessionTask(Update):
    id: str
    week: int
    hours: int
    milestone: str
    session: str
    requirements: list[str]


class Plan(Record):
    id: str
    revision: int
    policy: str = POLICY
    knowledge: str = KB
    graph: str = GRAPH
    fingerprint: str
    preferences: Preferences
    goals: list[Goal]
    resources: list[Lesson]
    tasks: list[SessionTask]
    version: int = 0
    assumed: list[str]
    notice: str = ("Approximate hours for practice with fictional data. Confirm your needs first. "
                   "Self-reported progress does not verify proficiency or change alignment. "
                   "Regeneration retains matching exercise sessions on this revision only. Export before changes.")

    @model_validator(mode="after")
    def grounded(self):
        ids = {r.id for r in self.resources}
        if len(ids) != len(self.resources) or len(ids) > MAX_RESOURCES or len(self.tasks) > MAX_TASKS:
            raise ValueError("Resource limits")
        for resource in self.resources:
            approved = portfolio(ids - {"portfolio"}) if resource.id == "portfolio" else catalog().nodes.get(resource.id)
            if resource != approved:
                raise ValueError("Unknown material")
            if set(resource.requires) - ids - set(self.assumed):
                raise ValueError("Missing prerequisite")
        if any(t.milestone not in ids for t in self.tasks):
            raise ValueError("Unknown task resource")
        return self


class Progress(Record):
    completed: int
    remaining: int
    milestones: int
    planned: int
    studied: int
    percent: int


def progress(plan):
    tasks = plan.tasks
    completed = sum(t.status == "COMPLETED" for t in tasks)
    open_ids = {t.milestone for t in tasks if t.status != "COMPLETED"}
    return Progress(completed=completed, remaining=len(tasks)-completed,
                    milestones=len({t.milestone for t in tasks} - open_ids),
                    planned=sum(t.hours for t in tasks), studied=sum(t.studied for t in tasks),
                    percent=round(completed*100/len(tasks)) if tasks else 0)


def classify(req, m):
    if req.category == "OTHER" and req.method in ("local_rule", "local_taxonomy", "reconciled"):
        return "ADMINISTRATIVE_REVIEW", "Confirm eligibility manually.", True
    if (req.category in ("EDUCATION", "CERTIFICATION", "EXPERIENCE")
            or any(q.kind == "duration" and q.status != "MET" for q in m.constraints)):
        return "QUALIFICATION_UNVERIFIED", "Check dates or credential records. Practice cannot substitute.", True
    if "CONTRADICTORY_EVIDENCE" in m.reasons or "MANUAL_REVIEW" in m.reasons:
        return "DOCUMENTATION_GAP", "Review scope and conflicting claims before deciding.", True
    if m.constraint_status == "BELOW":
        return "PROFICIENCY_GAP", "Stated level is below target. Practice and reassess.", False
    if m.constraint_status == "UNVERIFIED":
        bridge = (" Compare related tools with native use." if
                  {"RELATED_CONTEXT", "COMPATIBILITY"}.intersection(m.reasons) else "")
        return "QUALIFICATION_UNVERIFIED", m.explanation + bridge + " Check the level before practice.", False
    if m.quality == "CONTEXTUAL":
        return "DOCUMENTATION_GAP", "Clarify your own action and result if accurate.", True
    if m.quality in ("MENTION_ONLY", "LEARNING_OR_FAMILIARITY"):
        return "PRACTICAL_EXPERIENCE_GAP", "Build on the mention with a verifiable exercise.", False
    if {"RELATED_CONTEXT", "COMPATIBILITY"}.intersection(m.reasons):
        return "RELATED_EXPERIENCE", "Inspect related tools as a starting point. Native use is unclear.", False
    return "LEARNING_GAP", "No affirmative evidence retrieved. Check what you already know.", False


def objectives(result, prefs):
    db = catalog()
    requirements = {r.requirement.id: r.requirement for r in result.results}
    groups = result.alignment.contributions
    available = {m.text for g in groups for m in g.members}
    if prefs.choices.keys() - available:
        raise ValueError("Select only current members")
    assumptions, blocked = set(), set()
    for group in groups:
        for m in group.members:
            node = db.lookup(m.text)
            choice = prefs.choices.get(m.text)
            if node and (choice == "know" or (m.lower == 1 and choice != "begin")):
                assumptions.add(node.id)
            if node and choice == "defer":
                blocked.add(node.id)

    def alternative(m):
        choice = prefs.choices.get(m.text)
        node = db.lookup(m.text)
        return (choice == "defer", choice not in ("prefer", "begin", "strengthen", "know"),
                not m.supporting_ids, not node, len(node.requires) if node else 0, m.text)

    goals = {}
    for group in sorted(groups, key=lambda g: PRIORITY[g.priority.value]):
        if group.lower == 1:
            continue
        req = requirements[group.requirement_ids[0]]
        members = group.members
        if group.relationship == "ANY_OF" and members:
            members = [min(members, key=alternative)]
        for m in members:
            if m.lower == 1:
                continue
            choice = prefs.choices.get(m.text)
            node = db.lookup(m.text)
            kind, reason, review = classify(req, m)
            if group.relationship == "ANY_OF":
                reason += " One option selected by preference, evidence and prerequisites."
            if kind == "DOCUMENTATION_GAP" and choice in ("strengthen", "begin") and m.quality == "CONTEXTUAL":
                review = False
            if choice == "know":
                review = True
                reason += " Self-reported knowledge only. Check documentation."
            if node and node.id in ADVANCED and choice != "begin" and (
                    choice == "strengthen" or (m.supporting_ids and req.proficiency
                                               and req.proficiency.lower() in ("excellent", "advanced", "expert"))):
                node = db.nodes[ADVANCED[node.id]]
            if not node and not review:
                reason += " No reviewed exercise available."
            disposition = "review" if review else "defer" if not node or choice == "defer" else "schedule"
            if choice == "defer":
                reason += " Deferred by choice."
            if choice in ("prefer", "strengthen", "begin"):
                reason += " Prioritized by your selection within this priority."
            key = (node.id if node else norm(m.text), review)
            if key in goals:
                old = goals[key]
                old.requirements = sorted(set(old.requirements + group.requirement_ids))
                old.evidence = sorted(set(old.evidence + m.evidence_ids))
                continue
            goals[key] = Goal(skill=m.text, requirements=list(group.requirement_ids),
                              evidence=list(m.evidence_ids), priority=group.priority.value,
                              kind=kind, reason=reason, lesson=node.id if node else None,
                              disposition=disposition)

    def rank(g):
        return (PRIORITY[g.priority], prefs.choices.get(g.skill) not in ("strengthen", "begin", "prefer"),
                g.kind != "PROFICIENCY_GAP", not (g.evidence and g.kind == "QUALIFICATION_UNVERIFIED"), g.kind == "DOCUMENTATION_GAP",
                db.nodes[g.lesson].hours if g.lesson else 99, g.skill)

    return sorted(goals.values(), key=rank), assumptions, blocked


PROJECTS = [
    ("Application support toolkit", "py sql cli logs ticket git sheet model", "Trace one fictional incident from input to resolution."),
    ("Service health lab", "fast rest docker kube graf prom metrics ci git", "Show a normal request and a simulated service failure."),
    ("Event pipeline", "py sql pg de kafka stream cass", "Trace sample events and reconcile counts after a replay."),
]


def portfolio(keys):
    for title, scope, brief in PROJECTS:
        links = [k for k in scope.split() if k in keys]
        if len(links) >= 2:
            return Lesson(id="portfolio", title=title, aliases=[], requires=links[:3], hours=2,
                          instructions=brief + " Combine the prerequisite outputs in a local project folder.",
                          deliverable="Two or more linked artifacts and a README with a reproducible example.",
                          check="Repeat the example with new synthetic inputs and record the difference.")
    return None


def generate(result, revision, prefs, identity):
    goals, assumed, blocked = objectives(result, prefs)
    db = catalog()
    if len(goals) > MAX_OBJECTIVES:
        raise ValueError("Narrow the requirement set")
    resources, tasks, covered = [], [], set(assumed)
    total = prefs.weeks * prefs.hours
    used = 0

    def allocate(node, refs):
        nonlocal used
        resources.append(node)
        covered.add(node.id)
        left = node.hours
        while left:
            duration = min(left, prefs.hours - used % prefs.hours)
            tasks.append(SessionTask(id=f"T{len(tasks)+1}", week=used//prefs.hours+1,
                                     hours=duration, milestone=node.id, requirements=list(refs),
                                     session=f"Hours {node.hours-left+1}–{node.hours-left+duration} of {node.hours}",
                                     status="NOT_STARTED", studied=0, note=""))
            used += duration
            left -= duration

    # Do not displace several core exercises with a single optional extension.
    core = {k: v for v, k in ADVANCED.items()}
    for g in goals:
        if (g.disposition == "schedule" and g.lesson in core
                and db.lookup(g.skill).id == core[g.lesson] and len(g.requirements) == 1
                and prefs.choices.get(g.skill) != "strengthen"):
            paths = {n.id for other in goals if other.disposition == "schedule"
                     and PRIORITY[other.priority] <= PRIORITY[g.priority]
                     for n in db.path(other.lesson, assumed)}
            if sum(db.nodes[k].hours for k in paths) + (2 if prefs.format == "project" else 0) > total:
                g.reason += " Advanced extension deferred to leave room for core practice."
                g.lesson = core[g.lesson]
    for g in goals:
        if g.disposition != "schedule":
            continue
        path = db.path(g.lesson, covered)
        # Reserve integration time ahead of preferred extras only after
        # enough core outputs exist. Never displace a required path.
        reserve = (2 if prefs.format == "project" and g.priority == "PREFERRED"
                   and portfolio(covered - assumed) else 0)
        if (blocked.intersection(n.id for n in path) or len(resources)+len(path) >= MAX_RESOURCES
                or used+sum(n.hours for n in path)+reserve > total
                or len(tasks)+sum(n.hours for n in path) >= MAX_TASKS):
            g.disposition = "defer"
            g.reason += " Full path exceeds remaining capacity or a prerequisite was deferred."
            continue
        if path:
            g.reason += f" Allow about {sum(n.hours for n in path)} h including new prerequisites."
        for node in path:
            allocate(node, g.requirements)
        if not path:
            g.reason += " Covered by another path or self-reported background."
            for t in tasks:
                if t.milestone == g.lesson:
                    t.requirements = sorted(set(t.requirements + g.requirements))
        if prefs.level == "beginner":
            for key in BACKGROUND.get(g.lesson, []):
                g.reason += " Helpful background: " + db.nodes[key].title + "."
    project = portfolio(covered - assumed)
    if (prefs.format == "project" and project and used+2 <= total and len(tasks)+2 <= MAX_TASKS):
        allocate(project, sorted({r for t in tasks if t.milestone in project.requires for r in t.requirements}))
    return Plan(id=identity, revision=revision, preferences=prefs, assumed=sorted(assumed),
                fingerprint=sha256(prefs.model_dump_json().encode()).hexdigest(),
                goals=goals, tasks=tasks, resources=resources)
