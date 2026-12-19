# Learning catalog maintenance

The catalog is an original collection of 34 self-contained exercises in knowledge_base/learning.psv, with 19 required edges and 24 title-based links to packaged taxonomy concepts. Three additional project templates live in src/roadmap.py. The local exercise is the resource. There are no paid recommendations, third-party course copies, invented links, verification dates or certificate claims. Materials are included in CareerLens. Tools used for labs may have their own installation and licensing requirements.

The lesson ID doubles as resource ID. The title describes the learning objective. Each record has explicit aliases, prerequisite IDs, approximate hours, steps, an artifact and a check. Runtime projection adds provenance, cost and optional taxonomy ID. Examples include a five-ticket SQL join, shell filtering, a local Git merge, a mock ticket board, Kafka replay and a hand-grounded RAG exercise. Use synthetic inputs only.

learning/1 and paths/1 are separate from the pinned recommendation manifest. Canonical matching uses the taxonomy normalizer plus exact catalog titles, aliases and applicable taxonomy aliases. No semantic-only recommendations. Each lookup returns zero or one primary exercise. Only approved prerequisite, extension and portfolio links expand that set. Linux is optional background for the command line. Python and REST are required for the chosen FastAPI exercise. A preference for beginner guidance can surface background hints. This is a practice sequence, not a universal skills hierarchy.

## Change review

1. Edit UTF-8 pipe-separated rows without embedded pipes. Keep IDs unique lowercase letters. Use commas for prerequisite and alias lists. Review technical accuracy, feasibility, data safety and attribution.
2. Validate the prerequisite and optional link references. Only the requires column creates edges. Background and optional extensions are separate typed-by-structure maps. Unknown fields, conflicting names, duplicate relationships, invalid taxonomy associations, missing dependencies and cycles fail closed.
3. Inspect the diff. Bump KB or GRAPH for changed semantics, including project or dependency edits. Update the SHA-256 PIN in src/learning.py only after review. Hash UTF-8 text with normalized LF line endings. Do not alter the taxonomy or recommendation manifest to add exercises.
4. Run the graph tests, planner tests, API tests and offline evaluation. Review deferred paths, unsupported terms and prerequisites. Extend future datasets separately from frozen annotations.
5. If external sources are added later, record exact publisher, URL, rights, cost uncertainty and genuine check date. Do not imply verification without evidence.

There is no independent educator endorsement. The material was authored and checked as part of this implementation. Completion criteria are for self-assessment.
