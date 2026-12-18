"""Offline, content-verified concept index. No parent expansion."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]/"data"/"taxonomy"
VERSION = "1.0.0"
CATEGORIES = {"TECHNICAL_SKILL", "TOOL_OR_PLATFORM", "DOMAIN_KNOWLEDGE", "SOFT_SKILL",
              "EDUCATION", "CERTIFICATION"}


class TaxonomyError(RuntimeError):
    pass


def norm(value):
    return re.sub(r"[\s‐‑–-]+", " ", value.strip().casefold())


def stable(label):
    return "skill:" + sha256(norm(label).encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Concept:
    id: str
    label: str
    aliases: tuple[str, ...]
    category: str
    domain: str
    parent: str | None
    ambiguous: tuple[str, ...]
    source: str
    external: tuple[str, ...]


def validate(rows):
    ids, names = set(), {}
    for c in rows:
        if (not c.label.strip() or stable(c.label)!=c.id or c.id in ids or c.category not in CATEGORIES
                or not c.domain.strip() or c.source not in ("onet-31.1","supplement-1.0.0")
                or bool(c.external)!=(c.source=="onet-31.1")
                or any(not re.fullmatch(r"\d+(?:\.[A-Za-z0-9]+)+", k) for k in c.external)):
            raise ValueError("Invalid concept or provenance")
        ids.add(c.id)
        for name in (c.label,*c.aliases):
            if not norm(name) or norm(name) in names or not re.search(r"\w",name):
                raise ValueError("Duplicate or empty taxonomy surface")
            names[norm(name)]=c
        if not set(c.ambiguous)<=set((c.label,*c.aliases)):
            raise ValueError("Unknown ambiguity rule")
    parents = {c.id:c.parent for c in rows}
    for key in parents:
        chain=set()
        while key is not None:
            if key not in ids or key in chain:
                raise ValueError("Broken or cyclic taxonomy parent")
            chain.add(key)
            key=parents[key]
    if not names:
        raise ValueError("Empty vocabulary")
    return names


def manifest(root=ROOT):
    data=json.loads((root/"manifest.json").read_bytes())
    if data["version"]!=VERSION or not re.fullmatch("[a-f0-9]{64}",data["sha256"]):
        raise ValueError("Unsupported taxonomy version")
    return data


class Index:
    def __init__(self, rows):
        self.names=validate(rows)
        # Single compiled longest-first alternation over original Unicode text.
        patterns=[r"[\s‐‑–-]+".join(re.escape(t) for t in k.split())
                  for k in sorted(self.names,key=lambda s:(-len(s),s))]
        self.pattern=re.compile(r"(?<![\w+#])(?:"+"|".join(patterns)+r")(?![\w+#])",re.I)

    def find(self,text):
        for hit in self.pattern.finditer(text):
            concept=self.names.get(norm(hit.group()))
            if concept:
                yield hit,concept


@lru_cache(maxsize=2)
def load(root=ROOT):
    try:
        start=perf_counter()
        info=manifest(root)
        raw=(root/"concepts.json").read_bytes()
        if sha256(raw).hexdigest()!=info["sha256"]:
            raise ValueError("Fingerprint mismatch")
        rows=[]
        for r in json.loads(raw):
            for field in ("aliases","external","ambiguous"):
                if not isinstance(r[field],list):
                    raise ValueError("Expected a list")
                r[field]=tuple(r[field])
            rows.append(Concept(**r))
        if len(rows)!=info["concepts"]:
            raise ValueError("Concept count")
        mid=perf_counter()
        index=Index(rows)
        index.fingerprint=info["sha256"]
        index.load_ms=(mid-start)*1000
        index.index_ms=(perf_counter()-mid)*1000
        return index
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
        raise TaxonomyError("Local taxonomy unavailable or incompatible. Verify the packaged data.") from exc
