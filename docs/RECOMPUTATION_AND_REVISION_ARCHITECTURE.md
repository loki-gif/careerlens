# Recalculation and revision architecture

Phase 9 retains the previous roadmap inside the expiring analysis entry but exposes only a stale marker and concurrency metadata after a revision. See [progress and replacement rules](LEARNING_ROADMAP_ARCHITECTURE.md). Export before applying edits.

## Application workflow

```mermaid
flowchart LR
  A[Upload and select extraction] --> B[Initial analysis]
  B --> C[Optional review]
  C --> D[Local draft]
  D --> E[Server validation]
  E --> F[Explicit apply]
  F --> G[Active analysis and comparison]
  G --> C
  G --> H[Request new advice]
```

## Revision lifecycle

```mermaid
stateDiagram-v2
  [*] --> Original
  Original --> Draft
  Draft --> Draft: Edit or undo
  Draft --> Checked: Validate
  Checked --> Draft: Back or invalid
  Checked --> Current: Apply succeeds
  Current --> Draft: Review or reset
  Current --> [*]: Delete or expire
  Original --> [*]: Delete or expire
```

Revision zero contains the frozen machine JobRequirement values. Each row retains its original and current value, machine or user source type, status and optional note. Confirming or excluding an edit retains its method. Exclusion remembers the prior status. Manual IDs use revision and operation position. A reset creates a new numbered revision. The last 20 summaries are retained, without full historical snapshots. Validation projects the next state and its timestamp is provisional. Drafts never reserve a revision.

## Atomic publication

```mermaid
sequenceDiagram
  participant UI
  participant API
  participant Store
  participant Core
  UI->>API: Apply with analysis ID and expected revision
  API->>Store: Read unexpired entry
  API->>API: Validate operations against snapshot
  opt Active requirements differ
    API->>Core: hybrid_match on stored evidence
    Core-->>API: Member and qualification assessments
    API->>Core: score_analysis including gaps
    Core-->>API: Alignment and contributions
  end
  API->>Core: Select recommendation targets locally
  API->>Store: Compare entry and swap complete view under lock
  alt Still current and within capacity
    Store-->>UI: Updated analysis with original deadline
  else Missing, replaced or over capacity
    Store-->>UI: Error without publication
  end
```

Validation and computation run on a private proposal. A calculation exception returns a sanitized retryable 503. The store checks identity again after purging expired records. Even a concurrent recommendation write can cause a conflict. Publication replaces one in-memory entry. There is no persistent transaction across processes. Use one trusted loopback worker. A disconnected client can miss a successful publication.

The service reuses structured evidence in its original order and the existing cached MiniLM model. Each changed active set recomputes all query and evidence vectors. There is no vector cache. Confirmation alone skips matching and scoring. User-defined Other conditions follow the local manual-review rule. Edited responsibilities use the explicit member text for retrieval. Use the complete action as the member if that context matters. Original extraction diagnostics, including adequacy flags, describe revision zero.

The existing evidence-alignment/v1 policy computes bounds, coverage, deduplication and gaps. The comparison computes each priority's assessable alignment from the sum of resolved weighted lower contributions divided by their resolved weight. Zero denominator means unavailable. Priority coverage is a different measure. The comparison omits satisfied alternatives from gaps and compares visible member and category labels. Identical labels can collapse in that display. Detailed gap records remain in the API.

## Recommendation invalidation

```mermaid
flowchart TD
  A[Apply any revision] --> B[Clear previous advice]
  A --> C[Change preview HMAC input]
  C --> D[Old permission rejected]
  B --> E[Explicit new request]
  E --> F[Local advice]
  E --> G[Build current context on demand]
  G --> H[New preview and consent]
  H --> I[Check revision and payload]
  I --> J[Existing plan validation and citations]
  J --> K[Compare entry before storing]
```

Selection runs on apply. Full contexts are rebuilt lazily from the current result during preview or explicit generation. Clearing advice even after confirmations is conservative. The signature binds the analysis, revision, generator version, provider, model and disclosed contexts. A stale request cannot overwrite a newer entry. Previously authorized in-flight network transmissions cannot be recalled.

## Source and privacy boundaries

```mermaid
flowchart LR
  Job[Decoded job in TTL store] --> S[Listed original statements]
  S --> V[Exact slice and boundary check]
  V --> R[Job requirements]
  U[Unsourced custom terms] --> R
  Resume[Parsed resume] --> E[Fixed evidence IDs]
  R --> M[Matching]
  E --> M
  N[Notes] --> X[Review and JSON export]
  R --> X
  M --> X
  M --> P[Separate approved context only]
```

Review inputs cannot set machine identity, offsets outside the source list, scores, evidence, authorization or revision counters. A verified slice does not certify a user's interpretation. Terms are untrusted data. The existing sensitive-context filter also checks edited labels and members. Notes are never inserted into requirement members. Browser state and exports contain sensitive data. A query for taxonomy suggestions is local HTTP GET, so protect URL logs. TTL and deletion govern server memory only.
