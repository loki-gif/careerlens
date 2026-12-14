# Phase 7.1 backend verification | 15 December 2026

## Starting point

Clean master at 7fe52ef, no remotes. [Live closure](PHASE_06_1_LIVE_RAG_STABILIZATION_REPORT.md) committed at fde9105 before API work. Report-only verification of four existing plan-v2 artifact sets matched the recorded identities and reviews. Excluding smoke, 45/49 category outcomes and 36/40 deliveries matched expectations, with four provider abstentions. Development missed its 90% delivery goal at 87.5%. No new Groq traffic or prompt changes.

## Changes

Added backend/app with routing, typed contracts, bounded upload handling, settings, safe errors, temporary store and recommendation adapter. Added backend/smoke.py, tests/api, requirements-api.txt and the generated [OpenAPI snapshot](openapi.json). Updated development dependencies, ignore rules, README and status. All src modules, CLI, policy and evaluation datasets remain unchanged. Tested CPython 3.13.13 on Windows. FastAPI and Uvicorn handle HTTP, python-multipart handles forms, Pydantic validates data, HTTP clients exercise the server and test harness. See [architecture and settings](BACKEND_ARCHITECTURE.md) and [endpoint examples](API_CONTRACT.md).

Local curated extraction, hybrid matching, scoring and rule-based recommendations require no provider key. Job transmission and selective resume-context transmission have different authorization controls. Live generation requires a matching preview and affirmative consent. Logs use operational metadata and omit contents. Run without access logs. Never treat record IDs, origin filtering or preview tokens as authentication. Deletion releases retained state but cannot recall exported files or external requests. Tests use synthetic content and provider doubles. No real external recommendation request was made through the API.

## Regression checks

With HF_HUB_OFFLINE=1 and CAREERLENS_LIVE=0, ran the following in the activated environment.

```powershell
python -m pip check
$env:CAREERLENS_INTEGRATION='0'
python -m pytest -q --tb=short
python -m pytest tests/api -q --tb=short
$env:CAREERLENS_INTEGRATION='1'
python -m pytest -q -m integration --tb=short
python -m backend.smoke --schema
```

| Run | Passed | Failed | Skipped | Deselected |
|---|---:|---:|---:|---:|
| Before API, offline | 377 | 0 | 2 | 0 |
| Before API, cached integration | 1 | 0 | 0 | 378 |
| Final offline, 11.21 s | 412 | 0 | 3 | 0 |
| API subset, 6.07 s | 35 | 0 | 1 | 0 |
| Final cached integration, 13.75 s | 2 | 0 | 0 | 413 |

Dependency check clean. Default skips cover opt-in cached integrations and live provider testing. The API subset overlaps the full run. Offline Hub warning confirmed use of cached model weights. The API integration checks model identity reuse.

Before and after, called evaluate in src.evaluate_matching, src.evaluate_scoring and src.evaluate_rag with cached MiniLM and controlled recommendation generation. Development hybrid precision/recall 0.94118/0.96970, holdout 1/1. Member, overall and constraint accuracy and gap F1 were 1 on both. Controlled category accuracy 1 on all splits, delivery 16/16, 10/10 and 14/14, guidance recall 0.9375, 1 and 1 respectively. These results measure synthetic fixtures and controlled generation only.

## Real loopback HTTP smoke

One worker on 127.0.0.1 port 8000, provider key removed from child. Startup through first health took 5010.55 ms including readiness polling. The same synthetic multipart TXT and job text produced 0.5 conditional alignment twice. Deleted the first record before the second upload. Warm weights remained in process. Values are elapsed client time and response body bytes in one run.

| Operation | HTTP | ms | Bytes |
|---|---:|---:|---:|
| Health | 200 | 2.66 | 64 |
| Configuration | 200 | 115.85 | 666 |
| Swagger HTML | 200 | 1.19 | 1019 |
| Schema | 200 | 64.52 | 43617 |
| Cold create including initialization | 201 | 51600.15 | 5536 |
| First delete | 204 | 2.79 | 0 |
| Warm create | 201 | 37.41 | 5536 |
| Analysis | 200 | 2.79 | 5536 |
| Evidence | 200 | 3.03 | 411 |
| Local recommendations | 200 | 151.99 | 4160 |
| Guidance | 200 | 3.48 | 419 |
| Preview | 200 | 21.61 | 2486 |
| Export | 200 | 2.96 | 9692 |
| Delete | 204 | 1.77 | 0 |
| Read after deletion | 404 | 2.27 | 163 |

Server stopped after smoke. Swagger HTML and schema retrieval were checked, browser rendering remains untested. Allow ample cold-request time. No throughput inference from this run. Slow uploads consume admission slots. Parser allocations and model memory can exceed serialized budgets. No OCR, parser sandbox, durable storage, accounts or shared workers. For Phase 7.2 generate client types and design explicit consent, waiting and expired states. In Phase 7.3 replay synthetic TXT, PDF and DOCX sizes under stepped concurrency, measure p50/p95 latency, memory peaks, rejection and cleanup rates, and test browser cancellation and stale previews before considering broader deployment.
