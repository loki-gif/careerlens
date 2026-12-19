"""Copy-on-write review operations. No resume or provider inputs in the draft contract."""
from datetime import datetime, timezone
from typing import Annotated, Literal
import re

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StringConstraints

from src.dynamic_requirement_extraction import DURATION, source_lines
from src.local_requirement_extraction import LEVEL
from src.schemas import CATEGORIES, JobRequirement, Priority, Source
from src.taxonomy import load, norm
from .errors import Failure

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
Status = Literal["UNREVIEWED", "CONFIRMED", "MODIFIED", "ADDED", "EXCLUDED"]
MAX_ITEMS = 200
MAX_HISTORY = 20


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Selection(Record):
    start: StrictInt = Field(ge=0)
    end: StrictInt = Field(gt=0)
    text: str = Field(min_length=1, max_length=20000)


class Interpretation(Record):
    text: Short
    priority: Priority
    category: Short
    relationship: Literal["SINGLE", "ANY_OF", "ALL_OF"]
    skills: list[Short] = Field(min_length=1, max_length=10)
    duration: Short | None = None
    proficiency: Short | None = None
    note: Note = ""


class Change(Record):
    action: Literal["confirm","edit","add","exclude","restore","reset","reset_all","dismiss","reopen"]
    target: Short | None = None
    value: Interpretation | None = None
    source: Selection | None = None
    confirmed: StrictBool = False


class Draft(Record):
    analysis_id: Short
    expected_revision: StrictInt = Field(ge=0)
    changes: list[Change] = Field(min_length=1, max_length=40)


class ReviewItem(Record):
    original: JobRequirement | None
    current: JobRequirement
    status: Status
    note: str = ""
    grounding: Literal["machine","selected","unsourced"]
    previous_status: Status | None = None


class Revision(Record):
    number: int
    created: datetime
    changes: tuple[str, ...]
    recalculated: bool
    recommendations_invalidated: bool
    previous_alignment: float | None
    previous_count: int


class Review(Record):
    api_version: Literal["v1"] = "v1"
    analysis_id: str
    revision: int
    items: tuple[ReviewItem, ...]
    sources: tuple[Source, ...]
    dismissed: tuple[int, ...]
    history: tuple[Revision, ...]
    active: int
    excluded: int
    added: int
    recommendation_targets: int | None = None


class Suggestion(Record):
    id: str
    label: str
    category: str
    aliases: tuple[str, ...]


def suggestions(query):
    key=norm(query)
    if not key:
        return []
    found={}
    for name,c in load().names.items():
        if key in name or key == c.id:
            rank=(name!=key, not name.startswith(key),len(name),c.label)
            if c.id not in found or rank<found[c.id][0]:
                found[c.id]=(rank,c)
    return [Suggestion(id=c.id,label=c.label,category=c.category,aliases=c.aliases)
            for _,c in sorted(found.values(),key=lambda x:x[0])[:10]]


def initial(key, result, job):
    items=tuple(ReviewItem(original=g.requirement,current=g.requirement,status="UNREVIEWED",
                           grounding="machine") for g in result.results)
    scope=result.metadata.extraction.local
    sources=tuple(s.source for s in scope.statements if s.source.text and s.decision!="excluded") if scope else (
        tuple(s for _,s in source_lines(job)))
    return Review(analysis_id=key,revision=0,items=items,sources=sources,dismissed=(),
                  active=len(items),excluded=0,added=0,history=())


def require(ok,message):
    if not ok:
        raise Failure(422,"INVALID_REVIEW",message)


def selection(review,job,ref):
    require(ref and 0<=ref.start<ref.end<=len(job) and job[ref.start:ref.end]==ref.text,
            "Select an exact original job statement.")
    source=next((s for s in review.sources if (s.start,s.end,s.text)==(ref.start,ref.end,ref.text)),None)
    require(source,"Choose a listed job statement from this analysis.")
    return source


def concept(term):
    c=load().names.get(norm(term))
    return c.id if c else norm(term)


def interpret(key,value,sources,examples,method):
    require(value.category in CATEGORIES,"Choose a supported category.")
    members=value.skills
    require((len(members)==1)==(value.relationship=="SINGLE"),
            "Single requires one member. All or Any requires two or more.")
    require(len({concept(t) for t in members})==len(members),"Remove duplicate skills and aliases.")
    for t in members:
        require(not re.search(r"[\x00-\x1f]|\b(?:and/or|either|one of)\b|[|()]|\bor\b",t,re.I)
                and (value.category=="RESPONSIBILITY" or not re.search(r"\band\b",t,re.I)),
                "Use separate members for alternatives or compounds. Nested groups need review.")
        c=load().names.get(norm(t))
        if c and c.category in ("EDUCATION","CERTIFICATION"):
            require(c.category==value.category,"Keep credentials and degrees in their own category.")
    for s in sources:
        if examples.get(s.start):
            require(value.relationship=="SINGLE","Keep illustrative examples under one parent.")
        require(not any(concept(t) in examples.get(s.start,set()) for t in members),
                "Examples cannot become scored members of this statement.")
    if value.duration:
        require(DURATION.fullmatch(value.duration),"Enter a duration such as 2 years or 6 months.")
        numbers=[float(n) for n in re.findall(r"\d+(?:\.\d+)?",value.duration)]
        require(not numbers or (numbers==sorted(numbers) and max(numbers)>0),"Check the duration range.")
    if value.proficiency:
        require(LEVEL.fullmatch(value.proficiency),"Choose a recognized level such as Advanced.")
    return JobRequirement(key,value.text,value.priority,sources[0].text if sources else None,
                          value.category,value.duration,value.proficiency,tuple(members),
                          value.relationship,method,sources,
                          "User interpretation. Verify qualifications independently.")


def active(items):
    return [i.current for i in items if i.status!="EXCLUDED"]


def propose(entry,draft):
    review=entry.view.review
    require(review.analysis_id==draft.analysis_id,"Draft belongs to another analysis.")
    if draft.expected_revision!=review.revision:
        raise Failure(409,"STALE_REVISION","Requirements changed. Reload the current revision before editing.")
    require(review.revision < 200,"Revision limit reached. Start another analysis.")
    items={i.current.id:i for i in review.items}
    dismissed=set(review.dismissed)
    seen=set()
    changes=[]
    scope=entry.result.metadata.extraction.local
    examples={s.source.start:{concept(t) for t in s.examples} for s in scope.statements} if scope else {}
    for op in draft.changes:
        action=op.action
        key=op.target
        needs_target=action in ("edit","confirm","reset","restore","exclude")
        require(needs_target==bool(key) and (op.value is not None)==(action in ("edit","add"))
                and (not op.source or action in ("add","dismiss","reopen"))
                and op.confirmed==(action=="reset_all"),"Check operation fields and reset confirmation.")
        if action=="reset_all":
            require(len(draft.changes)==1,"Apply reset all separately.")
            items={k:ReviewItem(original=i.original,current=i.original,status="UNREVIEWED",grounding="machine")
                   for k,i in items.items() if i.original}
            dismissed.clear()
            changes.append("Reset to original extraction")
            continue
        source=selection(review,entry.job,op.source) if op.source else None
        if action in ("dismiss","reopen"):
            require(source and scope and any(s.source==source and s.decision=="review" for s in scope.statements),
                    "Choose an unresolved statement.")
            require((source.start in dismissed)==(action=="reopen"),"Check statement status.")
            require(source.start not in seen,"Only one action per statement.")
            seen.add(source.start)
            if action=="dismiss":
                dismissed.add(source.start)
            else:
                dismissed.remove(source.start)
            changes.append(f"{action.title()} statement at {source.start}")
            continue
        if action=="add":
            require(len(items)<MAX_ITEMS,"Requirement limit reached.")
            key=f"U{review.revision+1}_{len(changes)+1}"
            require(key not in items,"Duplicate requirement identifier.")
            req=interpret(key,op.value,(source,) if source else (),examples,"user_added")
            items[key]=ReviewItem(original=None,current=req,note=op.value.note,status="ADDED",
                                  grounding="selected" if source else "unsourced")
            changes.append(f"Add {key} · {req.text}")
            continue
        require(key in items and key not in seen,"Unknown or repeated requirement identifier.")
        seen.add(key)
        item=items[key]
        old=item.current
        require(action=="reset" or (item.status=="EXCLUDED")==(action=="restore"),
                "Restore an excluded requirement before editing it.")
        update={}
        detail=""
        if action=="edit":
            if any(examples.get(s.start) for s in old.sources):
                require([concept(t) for t in op.value.skills]==[concept(t) for t in old.skills],
                        "Keep the illustrative parent or exclude it and add a separate requirement.")
            req=interpret(key,op.value,old.sources,examples,"user_edited")
            update=dict(current=req,status="MODIFIED",note=op.value.note)
            detail=f" → {req.text} · {old.priority.value} → {req.priority.value} · {old.relationship} → {req.relationship}"
        elif action=="confirm":
            update=dict(status="CONFIRMED")
        elif action=="exclude":
            update=dict(status="EXCLUDED",previous_status=item.status)
        elif action=="restore":
            update=dict(status=item.previous_status,previous_status=None)
        elif action=="reset":
            require(item.original,"Exclude a manual addition or reset all.")
            update=dict(current=item.original,status="UNREVIEWED",previous_status=None,note="")
        items[key]=item.model_copy(update=update)
        changes.append(f"{action.title()} {key} · {old.text}{detail}")
    rows=tuple(items.values())
    current=active(rows)
    require(not any(s.start in dismissed for r in current for s in r.sources),
            "Reopen a dismissed source or exclude the linked requirement first.")
    changed=current!=active(review.items)
    revision=Revision(number=review.revision+1,created=datetime.now(timezone.utc),changes=tuple(changes),
                      recalculated=changed,recommendations_invalidated=True,
                      previous_alignment=entry.view.alignment.assessable_alignment,previous_count=review.active)
    return review.model_copy(update=dict(items=rows,revision=revision.number,
        recommendation_targets=None,history=(*review.history,revision)[-MAX_HISTORY:],dismissed=tuple(sorted(dismissed)),
        active=len(current),excluded=len(rows)-len(current),
        added=sum(not i.original and i.status!="EXCLUDED" for i in rows)))
