"""Source-first extraction and optional proposal-only enrichment."""
from collections import Counter
from dataclasses import replace
import re
from time import perf_counter

from .dynamic_requirement_extraction import DURATION, source_lines, validate, normalize
from .extraction_plan import Budget, process, code_for
from .competencies import extend
from .job_statements import statements, mentions, BULLET
from .provider import ExtractionError, Groq
from .requirement_relationships import partition, EXAMPLE
from .schemas import Extraction, JobRequirement, LocalScope, Priority
from .taxonomy import load, VERSION, TaxonomyError, norm

ACTION=re.compile(r"^(?:you (?:will|must) )?(?:prepare|investigate|diagnose|monitor|implement|define|"
                  r"build|develop|create|manage|lead|configure|deploy|maintain|document|audit|"
                  r"collaborate|coordinate|troubleshoot|perform|present|publish|participate|"
                  r"design|review|ensure|write|track|optimize|operate|test|migrate|reconcile|"
                  r"secure|automate|support|verify|provide|evaluate|integrate|trace|analyze|use)\b",re.I)
LEVEL=re.compile(r"\b(?:excellent|deep understanding|exposure|professional experience|basic|familiarity|working knowledge|intermediate|strong understanding|"
                 r"advanced|hands-on|expert(?:-level)?|beginner|proficient|proficiency|fluent)\b",re.I)
ADMIN=re.compile(r"\b(?:availability|available immediately|work authori[sz]ation|authorized to work|"
                 r"willing to travel|must travel|travel required|must be based|willing to work (?:shifts|nights)|work permit|willing to relocate|must reside|able to work|shift work|graduat(?:ing|ion) in \d{4})\b",re.I)
EDU=re.compile(r"\b(?:degree|bachelor|master['’]?s|ph\.?d|graduates?|diploma|enroll(?:ed|ment)|university)\b",re.I)
UNKNOWN=re.compile(r"\b(?:[A-Z][a-z]+[A-Z][\w.+#-]*|[A-Z]{2,}[0-9]*|[A-Z]\w+[-.]\d+)\b")
ROLE=re.compile(r"\b(?:engineer|analyst|developer|administrator|scientist|tester|specialist|architect|consultant)$",re.I)


def requirement(st,skills,category,relation="SINGLE",duration=None,level=None,origin="local_rule"):
    src=st.source
    label=(" or " if relation=="ANY_OF" else " and ").join(skills)
    limitation=None
    if category in ("EXPERIENCE","EDUCATION","CERTIFICATION","OTHER","RESPONSIBILITY") or level:
        limitation="Review the source. A technology mention cannot verify this task or qualification."
    if st.examples:
        limitation="Illustrative examples are context only."
    return JobRequirement("",label,src.priority,src.text,category,duration,level,
                          tuple(skills),relation,origin,(src,),limitation)


def unknowns(st):
    text=st.source.text
    stop=EXAMPLE.search(text)
    head=text[:stop.start()] if stop else text
    def free(m):
        return not any(h.start<=st.source.start+m.start()<h.end for h in st.mentions)
    output=[m[0] for m in UNKNOWN.finditer(head) if free(m) and m[0] not in
            {"AND","OR","MUST","REQUIRED","PREFERRED","THE","PDF","API","APIs","QA","UI","UX"}]
    if not st.mentions and not output:
        # Descriptive noun phrases remain review-only and never qualify as single tool names.
        phrase=re.fullmatch(r"(?:experience with|knowledge of|familiarity with) "
                            r"([a-z][\w-]+(?: [a-z][\w-]+){1,4})\.?",head,re.I)
        if phrase and not re.search(r"\b(?:and|or)\b",head,re.I):
            output.append(phrase[1])
        named=re.fullmatch(r"(?:Experience with |Knowledge of |Use )?([A-Z][a-zA-Z0-9.+#-]+)[.]?",head)
        if named and st.section!="general":
            output.append(named[1].rstrip("."))
    return list(dict.fromkeys(output))


FIELD = re.compile(r"(?:[a-z]+(?: [a-z]+)? engineering|(?:a )?related (?:fields?|disciplines?)|"
                   r"equivalent (?:practical |professional )?experience)",re.I)


def academic_choice(st,text):
    """Retain complete fields and their alternatives instead of generic Engineering."""
    prefix=re.search(r"\b(?:degree|diploma|graduates?|bachelor['\u2019]?s|master['\u2019]?s) in ",text,re.I)
    if not prefix:
        return None
    tail=re.split(r"\s+(?:are welcome|is (?:preferred|required)|required|preferred)$",
                  text[prefix.end():],flags=re.I)[0]
    terms=re.split(r"\s+or\s+",tail,flags=re.I)
    if ("," in tail or re.search(r"\band\b",tail,re.I) or
            not all(FIELD.fullmatch(t) or any(m.category=="EDUCATION" and
                    norm(m.surface)==norm(t) for m in st.mentions) for t in terms)):
        st.reason="unresolved academic specialization"
        return []
    st.cues.extend(replace(st.source,text=m[0],start=st.source.start+m.start(),end=st.source.start+m.end())
                   for m in re.finditer(r"\bor\b",st.source.text,re.I))
    return [requirement(st,terms,"EDUCATION","ANY_OF" if len(terms)>1 else "SINGLE")]


def interpret(st,index,layer):
    if layer!="lookup" and (st.decision=="excluded" or st.reason):
        return []
    src=st.source
    text=BULLET.sub("",src.text).strip(" .")
    if layer!="lookup" and ROLE.search(text) and st.section=="general" and st.line==1:
        st.decision,st.reason="excluded","role title"
        return []
    hits=mentions(st,index,layer!="lookup")
    if layer in ("lookup","context"):
        return [requirement(st,[m.label],m.category,origin="local_taxonomy") for m in hits]
    full=layer=="full"
    if full:
        hits=extend(st,index)
    duration=DURATION.search(text) if full else None
    level=LEVEL.search(text) if full else None
    if full and re.search(r"\b(?:one|two|three|\d+) (?:cloud )?platforms? and (?:one|two|three|\d+)",text,re.I):
        st.reason="unrepresentable cardinality"
        return []
    if full and ADMIN.search(text):
        criterion=re.sub(r"\s+is (?:required|preferred)$","",text,flags=re.I)
        return [requirement(st,[criterion],"OTHER")]
    cert=full and (re.search(r"\b(?:certification|certified|certificate|licen[sc]e)\b",text,re.I)
                   or st.section.startswith("certification"))
    if full and EDU.search(text) and not duration and not cert:
        academic=academic_choice(st,text)
        if academic is not None:
            return academic
    if full and re.search(r"equivalent (?:practical |professional )?experience|currently enrolled|graduation year",text,re.I):
        st.reason="manual eligibility review"
        return []
    degree=full and (EDU.search(text) or st.section=="education")
    if cert and not any(h.category=="CERTIFICATION" for h in hits):
        st.reason="verify exact credential"
        return []
    if degree:
        hits=[h for h in hits if h.category=="EDUCATION"]
        if not hits:
            return [requirement(st,[text],"EDUCATION")]
    if any(h.ambiguous for h in st.mentions):
        st.reason="ambiguous term or compatibility reference"
        return []
    if full and len(DURATION.findall(text))>1:
        st.reason="multiple duration scopes"
        return []
    if duration:
        limits=[float(v) for v in re.findall(r"\d+(?:\.\d+)?",duration[0])]
        if limits and (limits!=sorted(limits) or max(limits)==0):
            st.reason="invalid duration"
            return []
    if duration and not hits:
        phrase=re.search(r"\b(?:(?:professional|operational|production|practical|industry|internship|work|cloud) )?experience\b",text,re.I)
        if phrase and not unknowns(st):
            return [requirement(st,[phrase[0]],"EXPERIENCE",duration=duration[0])]
    if not degree:
        st.unknown=unknowns(st)
    if st.unknown and hits and not re.search(r"\bor\b|either|one of",text,re.I) and re.search(r"\band\b",text,re.I):
        st.reason="partial: unknown coordinated term"
    elif st.unknown:
        st.reason="unknown technology"
        return []
    if full and not hits and re.search(r"\b(?:fresher|freshers|enrollment|graduation|internship)\b",text,re.I):
        st.reason="manual eligibility review"
        return []
    if not hits and full and not EXAMPLE.search(text):
        if ACTION.match(text) and len(text.split())>=3:
            return [requirement(st,[text],"RESPONSIBILITY")]
        if re.search(r"practical exposure",text,re.I):
            return [requirement(st,[text],"EXPERIENCE")]
    if full and hits:
        marker=EXAMPLE.search(src.text)
        if marker and re.search(r"\bat least one (?:\w+ ){0,2}language\b",src.text[:marker.start()],re.I):
            children=[m for m in hits if m.start>=src.start+marker.end()]
            if len({m.concept_id for m in children})<2 or re.search(r"\band\b",src.text[marker.end():],re.I):
                st.reason="unresolved non-exhaustive family"
                return []
            item=requirement(st,list(dict.fromkeys(m.label for m in children)),"TECHNICAL_SKILL",
                             "ANY_OF",duration[0] if duration else None,level[0] if level else None)
            return [replace(item,limitation="Non-exhaustive language family. Other languages may qualify. Review manually.")]
        preference=re.search(r",\s*preferably\s+",src.text,re.I)
        if preference:
            if len(hits)!=2 or not hits[0].end<=src.start+preference.start()<hits[1].start or duration:
                st.reason="ambiguous preferred example"
                return []
            core,tool=hits
            parent=requirement(st,[core.label],core.category,level=level[0] if level else None)
            child=requirement(st,[tool.label],tool.category)
            return [parent,replace(child,priority=Priority.PREFERRED,limitation="Preferred example only.")]
        levels=list(LEVEL.finditer(src.text))
        if (len(levels)==2 and len(hits)==1 and levels[1][0].casefold()=="proficiency"
                and levels[0].end()<=hits[0].start-src.start<hits[0].end-src.start<=levels[1].start()):
            levels=levels[:1]
        if len(levels)>1:
            if (len(levels)==len(hits)==2 and not duration and not re.search(r"\bor\b",text,re.I)
                    and levels[0].end()<=hits[0].start-src.start<hits[0].end-src.start<=levels[1].start()
                    and levels[1].end()<=hits[1].start-src.start and re.search(r"\band\b",text,re.I)):
                return [requirement(st,[m.label],m.category,level=q[0]) for m,q in zip(hits,levels)]
            st.reason="multiple proficiency scopes"
            return []
        if (len(hits)==1 and not marker and not ACTION.match(text)
                and re.search(r"\band\s+(?:[a-z-]+\s+){1,4}[a-z-]+[.]?$",src.text[hits[0].end-src.start:],re.I)):
            st.reason="partial: review additional competency"
    groups=partition(st,hits)
    items=[]
    for members,relation in groups:
        category=members[0].category
        if degree:
            category="EDUCATION"
        elif duration:
            category="EXPERIENCE"
        elif (ACTION.match(text) and not st.examples and
              category not in ("EDUCATION","CERTIFICATION","SOFT_SKILL") and
              not re.match(r"^(?:you (?:will|must) )?use\b",text,re.I)):
            category="RESPONSIBILITY"
            # Keep full action and object for direct duties, preserve distinct coordinated members.
            if (full and not members[0].concept_id.startswith("phrase:") and relation=="SINGLE" and len(groups)==1 and len(text.split())>=3
                    and not re.search(r"\b(?:and|or|using|via|with|for|to|in)\b",text,re.I)):
                items.append(requirement(st,[text],category,level=level[0] if level else None))
                continue
        if category=="EDUCATION" and not degree:
            st.reason="education or domain ambiguity"
            return []
        item=requirement(st,[m.label for m in members],category,relation,
                         duration[0] if duration else None,level[0] if level else None,"local_taxonomy")
        items.append(replace(item,text=text) if category=="RESPONSIBILITY" else item)
    return items


def merge(rows,meta):
    unique={}
    # Preserve existing IDs when enrichment fills earlier lines.
    for r in sorted(rows,key=lambda r:(r.method=="llm_enriched",r.sources[0].start)):
        text=BULLET.sub("",r.source_text).strip(" .")
        task=norm(text) if ACTION.match(text) or r.category=="RESPONSIBILITY" else ""
        key=(tuple(sorted(map(norm,r.skills))),r.relationship,norm(r.duration or ""),
             norm(r.proficiency or ""),task)
        if key not in unique:
            unique[key]=replace(r,id=f"R{len(unique)+1}")
            continue
        prev=unique[key]
        if prev.category!=r.category:
            meta.category_conflicts+=1
            meta.local.conflicts.append(f"{prev.id} category conflict. First source retained.")
        if {prev.priority,r.priority}=={Priority.REQUIRED,Priority.PREFERRED}:
            meta.local.conflicts.append(f"{prev.id} priority conflict. Explicit required takes precedence.")
        priority=next(p for p in Priority if p in (prev.priority,r.priority))
        unique[key]=replace(prev,priority=priority,sources=tuple(dict.fromkeys(prev.sources+r.sources)),
                            method=prev.method if prev.method==r.method else "reconciled")
        meta.duplicates+=1
    return list(unique.values())


def eligible(st):
    # Only single-line named unknowns. Avoid sending examples, contact data, and unsupported logic.
    t=st.source.text
    return (st.reason=="unknown technology" and re.fullmatch(
            r"(?:[-•]\s*)?(?:(?:experience (?:with|in)|knowledge of|use|proficiency in|familiarity with|"
            r"required:|preferred:|tool:)\s+)?" + re.escape(st.unknown[0]) +
            r"(?: (?:experience|is required|is preferred))?\.?", t, re.I)
             and len(st.unknown)==1 and not st.mentions and len(st.unknown[0])<=64
             and len(st.unknown[0].split())==1
             and not re.search(r"secret|password|token|api.?key|credential|ignore|prompt|instruction|"
                               r"resume|candidate|contact|phone|email|gsk_|sk-",st.unknown[0],re.I)
            and len(t)<=400 and len(t.splitlines())==1 and not EXAMPLE.search(t)
            and not re.search(r"\b(?:and|or|ignore|instructions?|prompt|token|password|key|secret|"
                              r"phone|email|resume|address|contact|applicant|name|candidate)\b|@|://",t,re.I)
            and bool(list(source_lines(t))))


def validate_enrichment(row,lines):
    if not isinstance(row,dict) or row.get("relationship")!="SINGLE":
        raise ValueError("expected single technology")
    if row.get("category") not in ("TECHNICAL_SKILL","TOOL_OR_PLATFORM"):
        raise ValueError("unexpected qualification")
    if row.get("duration") is not None or not isinstance(row.get("skills"),list) or len(row["skills"])!=1:
        raise ValueError("invalid enrichment constraints")
    item=validate(row,lines)
    if norm(row["skills"][0])!=norm(item.skills[0]):
        raise ValueError("expected exact technology name")
    level=LEVEL.search(item.source_text)
    if item.proficiency and (not level or norm(item.proficiency)!=norm(level[0])):
        raise ValueError("unsupported level")
    return item


def enrich(scope,selected,meta,provider,budget):
    provider=provider or Groq()
    meta.provider,meta.model=provider.name,provider.model
    limits=Budget(chars=900,units=10,chunks=3,requests=4,retries=1,wait=8,seconds=45,rows=30,
                  corrections=0,output_tokens=1024)
    if budget:
        limits=Budget(**{k:min(v,getattr(budget,k)) for k,v in vars(limits).items()})
    start=perf_counter()
    try:
        if isinstance(provider,Groq):
            provider.enrichment=True
        proposals=process({n:s.source for n,s in selected.items()},provider,meta,validate_enrichment,limits)
    except ExtractionError as exc:
        meta.fallback=True
        meta.fallback_reason=code_for(exc)
        meta.status="PARTIAL_EXTRACTION"
        scope.enrichment="provider failed"
        meta.warnings.append("Optional enrichment failed. Local groups retained.")
        return []
    finally:
        if isinstance(provider,Groq):
            provider.enrichment=False
        scope.provider_ms=round((perf_counter()-start)*1000,3)
    reconcile_start=perf_counter()
    extra=[]
    for n,st in selected.items():
        candidates=[r for r in proposals if r.sources[0]==st.source]
        if not candidates:
            st.reason="no valid enrichment proposal"
            continue
        candidate=candidates[0]
        meta.duplicates+=candidates.count(candidate)-1
        if (any(r!=candidate for r in candidates) or candidate.relationship!="SINGLE"
                or candidate.skills!=(normalize(st.unknown[0]),)
                or candidate.category not in ("TOOL_OR_PLATFORM","TECHNICAL_SKILL","EXPERIENCE")
                or (LEVEL.search(st.source.text) and not candidate.proficiency)):
            st.reason="proposal conflicts with source or qualification"
            scope.conflicts.append(f"Line {n}: {st.reason}")
            meta.rejected+=len(candidates)
            meta.remaining_rejected+=len(candidates)
            meta.status="PARTIAL_EXTRACTION"
            continue
        st.decision,st.reason="accepted","validated external proposal"
        extra.append(replace(candidate,method="llm_enriched"))
    scope.reconciliation_ms=round((perf_counter()-reconcile_start)*1000,3)
    scope.enriched=len(extra)
    scope.enrichment="accepted proposals" if extra else "no accepted proposals"
    if extra:
        meta.method="hybrid"
    return extra


def extract_local(job,meta,provider=None,authorized=False,budget=None,*,layer="full"):
    start=perf_counter()
    try:
        index=load()
    except TaxonomyError as exc:
        raise ExtractionError(str(exc)) from exc
    scope=meta.local=LocalScope(VERSION,index.fingerprint)
    meta.method="local"
    meta.status="ALL_PLANNED_SECTIONS_PROCESSED"
    rows=[]
    for st in statements(job,index):
        scope.statements.append(st)
        found=interpret(st,index,layer)
        scope.detected+=len(st.mentions)
        if found:
            if not st.reason.startswith("partial:"):
                st.decision,st.reason="accepted",found[0].method
            rows.extend(found)
        elif not st.reason:
            st.reason="no reliable requirement interpretation"
    meta.initial_accepted=len(rows)
    rows=merge(rows,meta)
    scope.local_groups=len(rows)
    now=perf_counter()
    scope.local_ms=round((now-start)*1000,3)
    if meta.requested_mode=="hybrid":
        potential=[st for st in scope.statements if eligible(st)]
        counts=Counter(st.line for st in potential)
        selected={st.line:st for st in potential if counts[st.line]==1}
        if not authorized:
            scope.enrichment="not authorized"
            meta.warnings.append("External enrichment not authorized. Used local NLP only.")
        elif not selected:
            scope.enrichment="no eligible statements"
        else:
            for st in selected.values():
                st.selected=True
                st.plan="selected unknown"
        scope.planning_ms=round((perf_counter()-now)*1000,3)
        if authorized and selected:
            rows.extend(enrich(scope,selected,meta,provider,budget))
    for statement in scope.statements:
        if not statement.selected:
            statement.plan = ("no permission" if not authorized and eligible(statement)
                              else "manual review" if statement.decision=="review"
                              else statement.reason)
    result=merge(rows,meta) if scope.enriched else rows
    if scope.enriched:
        scope.enriched=len(result)-scope.local_groups
    meta.sections={str(st.line):"local" for st in scope.statements if st.decision!="excluded"}
    meta.uncovered_lines=sorted({st.line for st in scope.statements if st.decision=="review"})
    meta.planned_processed=meta.status!="PARTIAL_EXTRACTION"
    if (meta.uncovered_lines or scope.conflicts) and meta.planned_processed:
        meta.status="REVIEW_RECOMMENDED"
    if meta.uncovered_lines:
        meta.warnings.append("Review unresolved statements. Alignment covers accepted groups only.")
    return result
