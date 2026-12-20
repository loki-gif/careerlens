"""One-process fixed TTL. Size accounting uses the serialized API representation."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from secrets import token_urlsafe
from threading import RLock
from time import monotonic

from src.schemas import AnalysisResult
from src.roadmap import Plan, MAX_BYTES
from .contracts import Analysis, EvidenceRecord
from .review import initial
from .errors import Failure


@dataclass(frozen=True)
class Entry:
    result: AnalysisResult
    view: Analysis
    deadline: float
    size: int
    job: str
    plan: Plan | None = None
    plan_date: str | None = None
    consent_nonce: str = field(default_factory=lambda: token_urlsafe(24))


class Store:
    def __init__(self, settings, clock=monotonic):
        self.settings = settings
        self.clock = clock
        self.lock = RLock()
        self.entries = {}

    def clear(self):
        with self.lock:
            self.entries.clear()

    def purge(self):
        with self.lock:
            now = self.clock()
            for key in list(self.entries):
                if self.entries[key].deadline <= now:
                    del self.entries[key]

    def get(self, key):
        with self.lock:
            self.purge()
            if key not in self.entries:
                raise Failure(404, "ANALYSIS_NOT_FOUND", "Analysis missing or expired. Submit it again.")
            return self.entries[key]

    def delete(self, key):
        with self.lock:
            self.get(key)
            del self.entries[key]

    def create(self, result, job=""):
        key = token_urlsafe(24)
        view = Analysis(analysis_id=key, review=initial(key, result, job), metadata=result.metadata, results=result.results,
                        evidence=[EvidenceRecord(evidence_id=f"E{i}", statement=e)
                                  for i, e in enumerate(result.evidence, 1)], alignment=result.alignment)
        return self._put(result, view, job=job)

    def publish(self, entry, result, view):
        return self._put(result, view, entry)

    def update(self, entry, report):
        return self._put(entry.result, entry.view.model_copy(update={"recommendations": report}), entry)

    def save_plan(self, entry, plan):
        return self._put(entry.result, entry.view, entry, plan=plan, return_entry=True)

    def _put(self, result, view, old=None, job="", plan=None, return_entry=False):
        plan = plan or (old.plan if old else None)
        plan_size = len(plan.model_dump_json().encode()) if plan else 0
        if plan_size > min(MAX_BYTES, self.settings.roadmap_bytes):
            raise Failure(413, "PLAN_LIMIT", "Reduce roadmap size or notes.")
        job = old.job if old else job
        size = len(view.model_dump_json().encode()) + len(job.encode()) + plan_size
        with self.lock:
            self.purge()
            if old and self.get(view.analysis_id) is not old:
                raise Failure(409, "ANALYSIS_CHANGED", "Another request updated the analysis.")
            used = sum(v.size for v in self.entries.values()) - (old.size if old else 0)
            if (not old and len(self.entries) >= self.settings.records) or used+size > self.settings.store_bytes:
                raise Failure(503, "STORE_FULL", "Delete a retained analysis or reduce input size.", True)
            deadline = old.deadline if old else self.clock()+self.settings.ttl_seconds
            created = old.plan_date if old else None
            if plan and (not old or not old.plan or old.plan.id != plan.id):
                created = datetime.now(timezone.utc).date().isoformat()
            self.entries[view.analysis_id] = Entry(result, view, deadline, size, job, plan, created)
            if return_entry:
                return self.entries[view.analysis_id]
        return view
