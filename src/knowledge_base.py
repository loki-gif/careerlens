"""Pinned, project-authored guidance. Only public guidance vectors are cached."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re

from sklearn.metrics.pairwise import cosine_similarity

from .semantic_matching import SemanticMatcher

MANIFEST = Path(__file__).resolve().parents[1] / "knowledge_base" / "manifest.json"
APPROVED = "f72b2838ba0dd741f9de2dcf53cd58f11c5235ed63c0cdc148364bcaeb8b76cf"


@dataclass(frozen=True)
class Chunk:
    id: str
    document: str
    title: str
    categories: tuple
    topics: tuple
    content: str
    version: str
    provenance: str
    author: str


def paragraphs(text, limit):
    """Each paragraph is one conditional instruction. Fail closed on unsafe splits."""
    group = ""
    for part in re.split(r"\n\s*\n", text.strip()):
        if not part or len(part) > limit:
            raise ValueError("Re-author oversized or empty guidance paragraph.")
        if group and len(group) + len(part) + 2 > limit:
            yield group
            group = ""
        group = (group + "\n\n" + part).strip()
    if group:
        yield group


def load(limit=500):
    raw = MANIFEST.read_text(encoding="utf8").encode()
    fingerprint = sha256(raw).hexdigest()
    if fingerprint != APPROVED:
        raise ValueError("Unapproved guidance manifest.")
    data = json.loads(raw)
    chunks, ids, seen = [], set(), set()
    for doc in data["documents"]:
        key = doc["id"]
        if not re.fullmatch(r"G[1-9]\d*", key) or key in ids or not doc["title"].strip():
            raise ValueError("Invalid guidance identity.")
        ids.add(key)
        for i, part in enumerate(paragraphs(doc["content"], limit), 1):
            if part in seen:
                continue
            seen.add(part)
            chunks.append(Chunk(key if i == 1 else f"{key}.{i}", key, doc["title"],
                                tuple(doc["category"]), tuple(doc["topics"]), part,
                                data["version"], data["provenance"], data["author"]))
    return tuple(chunks), fingerprint


@lru_cache(maxsize=4)
def _vectors(schema, fingerprint, limit, model_name, model, chunks):
    return model.encode([f"{c.title} {' '.join(c.topics)}. {c.content}" for c in chunks])


def retrieve(queries, config, options, model=None):
    chunks, fingerprint = load(options.chunk_chars)
    encoder = SemanticMatcher(config=config, model=model).model
    vectors = _vectors(1, fingerprint, options.chunk_chars, config.model_name, encoder, chunks)
    matrix = cosine_similarity(encoder.encode([q for _, q in queries]), vectors)
    results = []
    for (topic, text), scores in zip(queries, matrix, strict=True):
        words = set(re.findall(r"\w+", text.splitlines()[0].lower()))
        ranked = []
        for chunk, score in zip(chunks, scores, strict=True):
            if topic not in chunk.categories:
                continue
            lexical = bool(words.intersection(t.lower() for t in chunk.topics))
            # Domain practice requires an explicit topic match.
            if len(chunk.categories) > 1 and not lexical:
                continue
            relevance = .4 + .5 * float(score) + .1 * lexical
            if relevance >= options.minimum:
                ranked.append((chunk, relevance))
        results.append(sorted(ranked, key=lambda x: (-x[1], x[0].id))[:options.guidance_k])
    return results
