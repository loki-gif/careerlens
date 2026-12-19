"""Project-authored learning materials. No runtime network or semantic expansion."""
import csv
from functools import lru_cache
from graphlib import TopologicalSorter
from hashlib import sha256
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from .knowledge_base import MANIFEST
from .taxonomy import load as taxonomy, norm

KB = "learning/1"
GRAPH = "paths/1"
PIN = "0ece2d7ce1bce363cd1460af3a6881d41dcfb0afd9c398df07027829a070d7f3"
MAX_NODES = 128
BACKGROUND = {"cli": ["linux"], "kafka": ["py"], "graf": ["prom"], "sql": ["model"]}
ADVANCED = {"sql": "queries", "docker": "compose"}


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Lesson(Record):
    id: str = Field(pattern="^[a-z]+$")
    title: str = Field(min_length=1)
    aliases: list[str]
    requires: list[str]
    hours: int = Field(ge=1, le=12)
    instructions: str = Field(min_length=1)
    deliverable: str = Field(min_length=1)
    check: str = Field(min_length=1)
    taxonomy_id: str | None = None
    provenance: Literal["CareerLens original exercise"] = "CareerLens original exercise"
    cost: Literal["Included"] = "Included"


class Catalog:
    def __init__(self, rows):
        index = taxonomy().names
        self.nodes = {}
        self.names = {}
        for item in rows:
            if item.id in self.nodes or len(self.nodes) >= MAX_NODES:
                raise ValueError("Duplicate or excessive lessons")
            concept = index.get(norm(item.title))
            if item.taxonomy_id and (not concept or item.taxonomy_id != concept.id):
                raise ValueError("Invalid taxonomy reference")
            for label in [item.title, *item.aliases, *(concept.aliases if concept else ())]:
                if not norm(label) or self.names.setdefault(norm(label), item.id) != item.id:
                    raise ValueError("Ambiguous lesson")
            self.nodes[item.id] = item
        for key, item in self.nodes.items():
            if len(set(item.requires)) != len(item.requires) or set(item.requires) - self.nodes.keys():
                raise ValueError("Invalid prerequisite")
        self.order = tuple(TopologicalSorter({k: v.requires for k, v in self.nodes.items()}).static_order())

    def lookup(self, label):
        return self.nodes.get(self.names.get(norm(label)))

    def path(self, target, done):
        needed = {target}
        for key in reversed(self.order):
            if key in needed and key not in done:
                needed.update(self.nodes[key].requires)
        return [self.nodes[k] for k in self.order if k in needed and k not in done]


@lru_cache(maxsize=1)
def catalog():
    text = MANIFEST.with_name("learning.psv").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != PIN:
        raise ValueError("Unapproved learning materials")
    rows = []
    for row in csv.DictReader(text.splitlines(), delimiter="|"):
        for field in ("aliases", "requires"):
            row[field] = row[field].split(",") if row[field] else []
        concept = taxonomy().names.get(norm(row["title"]))
        rows.append(Lesson(**row, taxonomy_id=concept.id if concept else None))
    result = Catalog(rows)
    for source, links in [*BACKGROUND.items(), *((k, [v]) for k, v in ADVANCED.items())]:
        if set([source, *links]) - result.nodes.keys() or len(set(links)) != len(links):
            raise ValueError("Invalid optional link")
    return result
