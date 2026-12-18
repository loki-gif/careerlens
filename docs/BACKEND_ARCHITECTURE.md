# How CareerLens serves a local application

## Phase 8.1 processing

Configuration checks the cached taxonomy. The upload boundary maps local and hybrid directly to AnalysisConfig and passes separate job consent. Local does not request an extraction provider. Hybrid filters job-only proposals and preserves accepted local groups on provider failures. The index is shared within the process. Per-job source decisions remain in the expiring analysis and private exports. [Core flow](LOCAL_NLP_ARCHITECTURE.md).

## Phase 7.3 | Local verification

The service delegates job-only batching to src/extraction_plan.py. Serial processing shares attempt and time budgets. The API exposes bounded diagnostic fields and preserves the existing in-memory lifecycle. [Design and limitations](EXTRACTION_RELIABILITY.md). The browser harness substitutes providers only in its isolated child process.

An API is an agreement between programs. A client sends a request with a method, address, headers and sometimes a body. Uvicorn listens on the loopback address. FastAPI chooses a Python function by method and path. For example, GET /health checks the server without loading MiniLM. POST /api/v1/analyses creates a resource and returns HTTP 201 and a JSON object. The browser can use the object's analysis_id for later requests.

## Follow an upload

1. A browser puts a resume file and job text or file into FormData. Multipart encoding separates the named parts with a boundary. See [FastAPI forms and files](https://fastapi.tiangolo.com/tutorial/request-forms-and-files/).
2. main.py restricts hosts and origins, reserves a processing slot and bounds incoming bytes before [Starlette multipart parsing](https://www.starlette.io/requests/). documents.py checks parts, filenames, signatures, container limits and text. A temporary path lets the original file reader work without trusting a client path. Cleanup runs even on failure. Limits reduce risk but document parsers still operate in the server process. See [OWASP upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).
3. The route runs synchronous analysis in a worker thread. src.analysis_service.analyze_texts extracts requirements and attributed evidence, performs hybrid retrieval and computes versioned alignment and gaps. The existing lazy MiniLM loader shares weights across analyses. Each request still performs its own encoding. With offline mode enabled the model must already exist locally.
4. contracts.py uses [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/) alongside engine types for validation and serialization. The response includes evidence and reasoning so treat even derived JSON as private. errors.py provides safe public messages. Retain the request ID for troubleshooting.
5. store.py protects records with a lock. A random ID points to a short-lived analysis and its latest report. Expiry uses a monotonic clock, checks on access and periodic cleanup. A second process would have different records and preview keys. A database would add retention and access-control responsibilities that a disposable local session does not need. Use [one Uvicorn worker](https://www.uvicorn.org/settings/).
6. recommendations.py calls the same recommendation service for local guidance, external context preview and authorized generation. The preview substitutes a local capture adapter for the provider. Confirm the displayed data before external use. The server checks the approved context again. See the [contract](API_CONTRACT.md) for separate job and evidence permissions.

## Operating limits

Set positive integers in the server environment before launch. Prefix each name below with CAREERLENS_.

| Setting | Default | Meaning |
|---|---:|---|
| FILE_BYTES | 5242880 | Each file |
| JOB_CHARS | 20000 | Job text |
| RESUME_CHARS | 60000 | Resume text |
| EXPANDED_BYTES | 20971520 | DOCX expansion |
| TTL_SECONDS | 900 | Fixed record lifetime |
| RECORDS | 20 | Maximum active analyses |
| STORE_BYTES | 33554432 | Serialized record budget, excludes object overhead |
| CONCURRENCY | 2 | Simultaneous POST operations including uploads |

## React handoff

Fetch configuration, render allowed choices, submit FormData, then use response.json() and check HTTP status. Render the grouped requirements, coverage, bounds and gaps. Follow evidence and guidance links on demand. Keep consent separate from display preferences. Render returned text as text, including filenames and model content. On expiry clear stale references and offer resubmission. Delete the analysis after use. Avoid browser persistence. Only run on a trusted computer. Another local process can access the API and CORS cannot authenticate users.
