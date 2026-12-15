"""Serial job-only extraction. Counters and diagnostics contain no source strings."""
from dataclasses import dataclass, replace
import re
from time import monotonic

from .rate_limits import recovery
from .provider import ExtractionError, Groq, RateLimited, RejectedResponse


@dataclass(frozen=True)
class Budget:
    chars: int = 1800
    units: int = 22
    chunks: int = 16
    requests: int = 18
    retries: int = 2
    wait: int = 30
    seconds: int = 150
    rows: int = 200
    output_tokens: int = 4096
    output_bytes: int = 500000

    def __post_init__(self):
        for key, n in vars(self).items():
            if type(n) is not int or n < (0 if key in ("retries", "wait") else 1):
                raise ValueError("Invalid extraction budget")
        if self.output_tokens > 65536:
            raise ValueError("Output exceeds default model limit")


def code_for(exc):
    if isinstance(exc, RateLimited):
        return "RATE_LIMIT"
    if isinstance(exc, TimeoutError):
        return "PROVIDER_TIMEOUT"
    text = str(exc).lower()
    for marker, code in (
        ("authentication", "PROVIDER_AUTHENTICATION_FAILED"),
        ("key missing", "PROVIDER_CONFIGURATION"),
        ("timeout", "PROVIDER_TIMEOUT"),
        ("length", "PROVIDER_OUTPUT_TRUNCATED"),
        ("malformed provider", "PROVIDER_INVALID_JSON"),
        ("schema", "PROVIDER_SCHEMA_REJECTED"),
        ("malformed requirement", "PROVIDER_SCHEMA_REJECTED"),
        ("failed validation", "REQUIREMENT_GROUNDING_REJECTED"),
        ("exceeded", "EXTRACTION_LIMIT_EXCEEDED"),
        ("http 413", "EXTRACTION_LIMIT_EXCEEDED"),
        ("request rejected", "PROVIDER_REQUEST_REJECTED"),
        ("unavailable", "PROVIDER_UNAVAILABLE"),
        ("no eligible", "NO_ELIGIBLE_LINES"),
    ):
        if marker in text:
            return code
    return "INVALID_PROVIDER_RESPONSE" if isinstance(exc, RejectedResponse) else "PROVIDER_FAILURE"


def plan(lines, budget):
    # Do not split a sentence or a hanging list joined by a conjunction.
    groups = []
    for i, s in lines.items():
        if groups and i == groups[-1][-1]+1 and (
                re.search(r"(?:,|\b(?:or|and))$", lines[i-1].text, re.I)
                or re.match(r"^(?:and|or)\b", s.text, re.I)):
            groups[-1].append(i)
        else:
            groups.append([i])
    batch, size, units = [], 0, 0
    for group in groups:
        n = sum(len(lines[i].text)+1 for i in group)
        cost = sum(1+len(re.findall(r"[,;]|\b(?:or|and)\b", lines[i].text, re.I)) for i in group)
        heading = lines[group[0]].text.endswith(":")
        paragraph = bool(batch and group[0] > batch[-1][-1]+1)
        if batch and (size+n > budget.chars or units+cost > budget.units
                      or ((heading or paragraph) and size >= budget.chars//2)):
            yield batch
            batch, size, units = [], 0, 0
        batch.append(group)
        size += n
        units += cost
    if batch:
        yield batch


def process(lines, provider, meta, validate, budget):
    start = monotonic()
    queue = list(plan(lines, budget))
    states = dict.fromkeys(lines, "unprocessed")
    valid, last, waited, stopped = [], None, 0, False
    real = isinstance(provider, Groq)
    original = provider.policy if real else None
    all_events = []
    while queue:
        groups = queue.pop(0)
        keys = [i for group in groups for i in group]
        chunk = {i: lines[i] for i in keys}
        tick = monotonic()
        info = dict(provider=str(meta.provider), model=str(meta.model), first_line=keys[0], last_line=keys[-1], chunk=meta.chunks+1)
        meta.diagnostics.append(info)
        if (stopped or meta.chunks >= budget.chunks or meta.requests >= budget.requests
                or tick-start >= budget.seconds or len(valid)+meta.rejected >= budget.rows
                or sum(len(s.text)+1 for s in chunk.values()) > budget.chars):
            last = last or ExtractionError("Extraction budget exceeded")
            info.update(code=code_for(last) if stopped else "EXTRACTION_LIMIT_EXCEEDED", status="unprocessed")
            if isinstance(last,RateLimited):
                states.update(dict.fromkeys(keys,"deferred"))
                info["status"]="deferred"
            continue
        meta.chunks += 1
        if real:
            provider.policy = replace(original, max_retries=min(original.max_retries,
                budget.requests-meta.requests-1, budget.retries-meta.retries),
                budget=min(original.budget, max(0, budget.wait-waited)))
            provider.deadline, provider.completion_tokens = start+budget.seconds, budget.output_tokens
            provider.max_bytes = budget.output_bytes
            provider.events, provider.usage = [], {}
            provider.line_priorities = {i:s.priority.value for i,s in chunk.items()}
        status = "processed"
        try:
            payload = provider.extract({i: s.text for i,s in chunk.items()})
            if (not isinstance(payload, dict) or set(payload) != {"requirements"}
                    or not isinstance(payload["requirements"], list)):
                raise RejectedResponse("Malformed requirement response")
            rows = payload["requirements"]
            before = len(valid)
            remaining = budget.rows-before-meta.rejected
            for i, row in enumerate(rows[:remaining], 1):
                try:
                    item = validate(row, chunk)
                except ValueError as exc:
                    meta.warnings.append(f"Rejected provider row {i}: {exc}")
                    meta.rejected += 1
                    continue
                if row["category"] != item.category:
                    meta.warnings.append(f"Resolved category conflict on provider row {i}")
                if row["priority"] != item.priority:
                    meta.warnings.append(f"Source priority overrides provider row {i}")
                valid.append(item)
            if len(rows) > remaining:
                meta.rejected += len(rows)-remaining
                raise ExtractionError("Requirement row limit exceeded")
            if rows and len(valid) == before:
                raise RejectedResponse("All extracted requirements failed validation", meta.warnings)
        except Exception as error:
            last = error if isinstance(error, ExtractionError) else ExtractionError(
                "Provider timeout" if isinstance(error, TimeoutError) else "External extraction provider failed")
            code = code_for(last)
            info["code"] = code
            info["retryable"] = code in ("PROVIDER_TIMEOUT","PROVIDER_UNAVAILABLE","RATE_LIMIT")
            status = "failed"
            if code == "PROVIDER_OUTPUT_TRUNCATED" and len(groups)>1:
                mid = len(groups)//2
                queue[:0] = [groups[:mid],groups[mid:]]
                meta.corrective += 1
                status = "split"
            if code in ("PROVIDER_CONFIGURATION","PROVIDER_AUTHENTICATION_FAILED","RATE_LIMIT",
                        "PROVIDER_UNAVAILABLE","PROVIDER_REQUEST_REJECTED","PROVIDER_TIMEOUT"):
                stopped = True
            if code == "RATE_LIMIT":
                status = "deferred"
                meta.deferrals += 1
        finally:
            events = provider.events if real else [{}]
            all_events.extend(events)
            meta.requests += len(events)
            meta.retries += max(0,len(events)-1)
            waited += sum(e.get("wait_s",0) for e in events)
            if real:
                provider.policy, provider.deadline = original, None
                provider.line_priorities = {}
                for k,n in provider.usage.items():
                    meta.usage[k] = meta.usage.get(k,0)+n
                    info[k] = n
            if events:
                headers = events[-1].get("limits", {})
                if queue and status == "processed" and (recovery(headers)>0 or
                        headers.get("remaining_requests")==0 or headers.get("remaining_tokens")==0):
                    stopped = True
                    last = RateLimited("Groq rate limit")
                    meta.deferrals += 1
                    info["quota_stop"] = True
                for key in ("finish","status"):
                    if key in events[-1]:
                        info["http" if key=="status" else key] = events[-1][key]
            info.update(status=status, ms=round((monotonic()-tick)*1000,2), attempts=len(events))
            states.update(dict.fromkeys(keys,status))
    if real:
        provider.events, provider.usage = all_events, meta.usage
    meta.sections = {str(n): state for n, state in states.items()}
    if last and not valid and any(s!="processed" for s in meta.sections.values()):
        last.diagnostics = meta.diagnostics
        raise last
    if meta.rejected or any(s!="processed" for s in meta.sections.values()):
        meta.status = "PARTIAL_EXTRACTION"
        meta.warnings.insert(0, "Extraction partial. Review failed lines and rejected rows before relying on alignment.")
    else:
        meta.status = "ALL_PLANNED_SECTIONS_PROCESSED"
    return valid
