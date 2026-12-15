"""Sequential, resumable execution on repository-owned synthetic fixtures only."""
from dataclasses import asdict
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import time

from .provider import Groq, PROMPT
from .rate_limits import recovery
from .schemas import JobRequirement, Source

SUCCESS = {"accepted", "partial"}
DATASETS = {"development": "jobs.json", "holdout": "holdout.json"}


def identity(mode, dataset, content):
    modules = ("provider", "extraction_plan", "dynamic_requirement_extraction", "extraction", "schemas",
               "rate_limits", "skill_extraction", "requirement_extraction", "text_cleaning", "evaluate", "benchmark")
    code = sha256()
    for name in modules:
        code.update(Path(__file__).with_name(name + ".py").read_bytes())
    return dict(version=2, mode=mode, dataset=dataset, dataset_sha256=sha256(content).hexdigest(),
                code_sha256=code.hexdigest(), prompt_sha256=sha256(PROMPT.encode()).hexdigest(),
                provider="groq" if mode == "dynamic" else None,
                model=Groq().model if mode == "dynamic" else None)


def save(path, state):
    if path is None:
        return
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        json.dump(state, stream, allow_nan=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(stream.name, path)


def unpack(row):
    return JobRequirement(**{**row, "sources": tuple(Source(**s) for s in row["sources"]),
                             "skills": tuple(row["skills"])})


def execute(mode, attempt, policy, dataset, delay, output, resume, retry_failed):
    if not math.isfinite(delay) or delay < 0:
        raise ValueError("Invalid request delay")
    if retry_failed and not resume:
        raise ValueError("--retry-failed requires --resume")
    path = Path(output) if output else None
    raw = (Path(__file__).resolve().parents[1] / "tests" / DATASETS[dataset]).read_bytes()
    jobs = json.loads(raw)
    fingerprint = identity(mode, dataset, raw)
    if resume:
        if not path:
            raise ValueError("--resume requires --output")
        state = json.loads(path.read_text(encoding="utf-8"))
        if state.get("identity") != fingerprint or len(state["rows"]) != len(jobs):
            raise ValueError("Incompatible checkpoint. Use a new output path.")
        state.pop("summary", None)
    else:
        state = dict(identity=fingerprint, rows=[None] * len(jobs), runs=[], next_call=0)
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch(exist_ok=False)
    run = dict(resumed=resume, retry_failed=retry_failed, policy=asdict(policy),
               request_delay=delay, pacing_s=0, recovery_s=0)
    state["runs"].append(run)
    save(path, state)
    for index, (role, job, *_) in enumerate(jobs):
        previous = state["rows"][index]
        if previous and (previous["status"] in SUCCESS or not retry_failed):
            continue
        if mode == "dynamic":
            remaining = max(0, state["next_call"] - time.time())
            if remaining > min(policy.max_delay, policy.budget):
                break
            pause = max(remaining, delay if run.get("calls") else 0)
            if pause:
                time.sleep(pause)
                run["pacing_s"] += pause
                run["recovery_s"] += remaining
        items, detail = attempt(job, mode, policy)
        run["calls"] = run.get("calls", 0) + 1
        detail.update(role=role, records=[asdict(item) for item in items])
        if previous:
            detail["history"] = previous.pop("history", []) + [previous]
        state["rows"][index] = detail
        last = (detail.get("events") or [{}])[-1]
        headers = last.get("limits", {})
        state["next_call"] = time.time() + recovery(headers)
        save(path, state)
        if (detail["status"] == "deferred" or headers.get("remaining_requests") == 0
                or last.get("status") in (400, 401, 403, 404)):
            break
    return jobs, state, path


def reliability(state):
    rows = [r for r in state["rows"] if r]
    history = [d for r in rows for d in r.get("history", []) + [r]]
    events = [event for d in history for event in d.get("events", [])]
    responses = [e["response_ms"] for e in events if "response_ms" in e]
    done = sum(r["status"] in SUCCESS for r in rows)
    failed = sum(r["status"] not in SUCCESS | {"deferred"} for r in rows)
    total = len(state["rows"])
    return dict(successful=done, failed=failed, deferred=total-done-failed,
                completion_rate=round(done / total, 5), attempts=len(events),
                retries=sum(d.get("retries", max(0, len(d.get("events", []))-1)) for d in history),
                rate_limit_failures=sum(r["status"] == "deferred" for r in rows),
                rate_limit_deferrals_total=sum(r["status"] == "deferred" for r in history),
                http_429=sum(e.get("status") == 429 for e in events),
                rate_limit_wait_s=sum(e.get("wait_s", 0) for e in events if e.get("status") == 429)
                                  + sum(r["recovery_s"] for r in state["runs"]),
                mean_response_ms=sum(responses)/len(responses) if responses else None,
                elapsed_ms=sum(d["ms"] for d in history)
                           + 1000 * sum(r["pacing_s"] for r in state["runs"]))
