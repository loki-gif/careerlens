# CareerLens security and privacy

## Local containers

Docker Desktop adds a trusted boundary around the local installation. A loopback NGINX proxy streams API traffic over a private internal network. The backend has no published port, default egress route or provider credential. The frontend also joins a publishing bridge. Default Compose therefore runs local features only. Model and dependency preparation contacts upstream hosts during builds, without user documents. Root filesystems are read-only and scratch areas use bounded tmpfs. Local Docker administrators can still inspect processes and logs. Restart loses retained analyses. No guarantees of physical erasure or multi-user isolation apply. See [deployment guide](DOCKER_DEPLOYMENT_GUIDE.md).

CareerLens is advisory software for reviewing documented evidence. Alignment describes assessed requirements. Coverage shows how much was assessable. Neither is a hiring probability, ATS outcome or verification of competence. Assess alternatives, qualifications and uncertainty before drawing conclusions. Proposed learning and self-reported progress never establish a resume claim.

## Trust boundaries

```mermaid
flowchart LR
    U[User and untrusted documents] --> B[Local React UI]
    B --> A[Loopback API and request boundary]
    A --> P[Document readers]
    P --> L[Local extraction and MiniLM]
    L --> S[Evidence assessment and scoring]
    S --> T[Temporary process store]
    T --> R[Revision checks and local reports]
    R --> B
    A --> G[Separate disclosure gates]
    G -->|Authorized context only| E[Optional provider]
    E --> V[Schema and reference checks]
    V --> A
```

Assume accidental disclosure, untrusted document instructions, malformed containers, stale requests, malicious origins, excessive resource usage and untrusted provider responses. Also assume the local machine and its operators are trusted. A process that knows a valid analysis ID can read, edit or delete it. A path/body match prevents accidental mixing across sessions but does not authenticate a person. Do not expose this version on a shared or public network.

## Temporary lifecycle

```mermaid
stateDiagram-v2
    [*] --> Reading
    Reading --> Failed: invalid or interrupted upload
    Reading --> Analyzed: validated text
    Analyzed --> Retained: successful admission
    Analyzed --> Failed: capacity reached
    Retained --> Retained: read or export at fixed deadline
    Retained --> Retained: checked revision or progress update
    Retained --> Removed: delete or expired purge or shutdown
    Failed --> [*]
    Removed --> [*]
```

The single-process store uses 24 random bytes per opaque ID and a monotonic 900-second default deadline. The stored analysis includes job text, evidence, metadata, edits and any generated advice and plan. Reads and updates purge expired entries. A background task sweeps at most every 30 seconds under normal scheduling. Deletion removes the entry under lock. Graceful shutdown explicitly clears references. Updates compare the current entry with the one read and retain the deadline. A client disconnect while receiving a body releases admission. After submission, work may finish despite client cancellation and results can remain until expiry. No promise of immediate interruption.

A database would prolong exposure beyond the current review session. Temporary state is intentional. Restart loses it. Python objects, in-flight threads, OS swap, crash dumps and temporary upload files can outlive a request. Removing references does not guarantee forensic erasure. Downloads, including JSON with private source details and IDs, must be managed separately. Do not put confidential files in synchronized output folders. Browser queries use no-store and zero inactive cache retention. The application does not save resumes to localStorage or IndexedDB.

## Ingestion

```mermaid
flowchart TD
    A[Envelope byte and time limits] --> B[Multipart field and filename checks]
    B --> C[Private generated path and signature]
    C --> D[PDF structure and page and content limits]
    C --> E[DOCX archive and XML checks]
    C --> F[UTF-8 TXT]
    D --> G[Readable text and character budgets]
    E --> G
    F --> G
    G --> H[Local pipeline]
    G -->|Failure| I[Sanitized error]
```

Only PDF, DOCX and UTF-8 TXT are accepted. No reliance on supplied MIME as proof of format. The API writes a generated temporary path in a private temporary directory, closes multipart handles and never serves that directory. ZIP entries are inspected without unpacking to user-controlled paths. Reject duplicate names, directory escape, unexpected compression, encryption, VBA projects, XML entity or DTD declarations and excessive archive size, ratio or count. PDF processing rejects invalid signatures, encrypted files, excessive pages and missing text. No OCR, script execution or macro execution is required. UTF-8 and printable Unicode are preserved subject to renderer font coverage.

Expansion checks reduce risk but cannot isolate a parser. Decoded content must first exist to measure it, and forms, fonts, images and nested objects can consume additional resources. See [pypdf extraction considerations](https://pypdf.readthedocs.io/en/stable/user/extract-text.html). Enforce external process limits and isolation before accepting arbitrary public uploads.

## External AI authorization

```mermaid
flowchart TD
    A[Choose extraction] --> B{Job permission?}
    B -->|No| C[Local or explicit dynamic refusal]
    B -->|Yes and external mode| D[Eligible job lines only]
    D --> E[Validate structured rows and source grounding]
    F[Preview advice locally] --> G[Bind entry and model and exact selected contexts]
    G --> H{Explicit resume permission and matching token?}
    H -->|No| I[Local guidance or refusal]
    H -->|Yes| J[Check context and current entry before sends]
    J --> K[Validate plan IDs and supporting references]
    K --> L[Local rendering or abstention]
```

A configured provider key never substitutes for permission. Local NLP and rule-based guidance work without a key. Auto and hybrid may use permitted job content only. The RAG preview binds the selected data, entry nonce, ID, revision, schema version and model with a process-local HMAC. A new entry after a write invalidates old approval. A retry uses the same serialized request and rechecks current entry before opening the provider connection. A request already transmitted cannot be recalled. Approval is bound to a snapshot and is not a globally single-use token. Concurrent calls before publication may overlap.

The engine treats uploaded instructions as data. It separates system and user messages and requests structured output without tools. Lexical rules can withhold suspicious contexts. Local validation checks categories, allowed IDs, evidence and guidance references and restricts factual text. The model cannot write files or update scores. Novel prompt injection and unsupported input claims remain possible. Review context before disclosure. Filtering cannot guarantee anonymity.

## Reports and logs

PDF options exclude evidence excerpts, job statements, advice and progress notes by default. Selected text is rendered literally with control characters normalized, common secrets masked and a 160-page limit. No conversion service. JSON is a detailed private export. Neither export provides encryption. For stale views refresh before retrying. Production logs must exclude paths containing IDs, query strings, uploads, prompts, provider headers and exception payloads. Current application logs use route templates, request IDs, status, timing and limited counts. Keep debug logs and browser traces private. Revoke and rotate any real credential exposed outside trusted configuration.
