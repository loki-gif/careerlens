# Deployment readiness | local only

## Phase 11.2

[Docker Desktop deployment](DOCKER_DEPLOYMENT_GUIDE.md) now serves a production build through local NGINX. It uses an internal API and a single prewarmed worker. The backend process listens on the container network only. Browser traffic uses the published frontend origin. See [verification](PHASE_11_2_DOCKER_CONTAINERIZATION_REPORT.md). User isolation, public ingress and parser isolation remain unresolved.

## Native Phase 11.1 baseline

Phase 11.1 retains a single-user loopback architecture. Public deployment is blocked. No container, account service, persistent data store or public listener was introduced.

## Windows startup

Use Python 3.13 and the existing project venv. Provision dependencies only when needed with python -m pip install -r requirements-dev.txt inside that environment and npm.cmd ci in frontend. Use the reviewed frontend lockfile. Inspect [.env.example](../.env.example) for defaults. Set environment variables in the relevant shell. There is no automatic backend dotenv loader. Never put secrets in VITE_ variables.

First PowerShell terminal from the repository root, with MiniLM already cached

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:CAREERLENS_LIVE = "0"
Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log --log-level info
```

Second terminal

```powershell
$env:VITE_API_URL = "http://127.0.0.1:8000"
Set-Location frontend
npm.cmd run dev
```

Open http://127.0.0.1:5173. Check liveness with Invoke-RestMethod http://127.0.0.1:8000/health and capabilities with Invoke-RestMethod http://127.0.0.1:8000/api/v1/configuration. Health is process liveness. Configuration checks local taxonomy and exposes availability flags. Neither forces model load. A cold request can take seconds. Smoke-test a synthetic analysis before accepting work. Missing model assets may return MODEL_UNAVAILABLE. Keep offline mode enabled for restricted operation.

## Configuration and capacity

| Control | Default | Scope |
| --- | --- | --- |
| CAREERLENS_FILE_BYTES | 5242880 | Per upload, plus bounded multipart envelope |
| CAREERLENS_RESUME_CHARS / JOB_CHARS | 60000 / 20000 | Extracted text, use CAREERLENS_ prefix for both |
| CAREERLENS_ARCHIVE_ENTRIES / EXPANDED_BYTES / COMPRESSION_RATIO | 512 / 20971520 / 200 | DOCX count, total expanded bytes and per-entry ratio |
| CAREERLENS_PDF_PAGES / PDF_STREAM_BYTES | 60 / 20971520 | Pages and cumulative decoded page content |
| CAREERLENS_BODY_SECONDS | 30 | Total body receive window for POST and PATCH |
| CAREERLENS_TTL_SECONDS | 900 | Fixed session duration |
| CAREERLENS_RECORDS / STORE_BYTES | 20 / 33554432 | Record count and serialized size accounting |
| CAREERLENS_CONCURRENCY | 2 | Concurrent POST/PATCH admissions, no application wait queue |
| CAREERLENS_ORIGINS | localhost and 127.0.0.1 on HTTP port 5173 | Comma-separated explicit HTTPS or loopback HTTP origins |
| VITE_DEADLINE_MS | 240000 | Browser request deadline, separate from server execution |

Use the full CAREERLENS_ prefix for every backend setting. Upload and capacity settings must be positive. JSON write bodies are limited to 16 KiB. A full store returns 503 STORE_FULL and occupied slots return 503 BUSY. Retry manually. Raising limits can exhaust resources. Size accounting is an estimate. PDF generation serializes font access and one admitted writer may wait for another. Threads, GET requests and server or OS connection queues are separate from this bound. A body timeout cannot interrupt CPU work.

One backend process owns the store, admission counter, model cache and consent secret. More workers would split sessions and duplicate memory. Model construction is lazy and lock-protected. Up to two model names are cached per process. The API uses all-MiniLM-L6-v2 from [sentence-transformers](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2). When online, SentenceTransformer may fetch weights on first use. HF_HOME controls the Hugging Face cache location. Pre-stage a trusted, reviewed model snapshot in a protected cache and verify its provenance and hashes. Keep offline mode for runtime. Remote custom code is not enabled by the application. The current model identifier is not revision-pinned. Do not point it at untrusted serialized artifacts.

Optional backend-only GROQ_API_KEY, GROQ_MODEL and GROQ_RAG_MODEL are independent of Vite. CAREERLENS_LIVE controls evaluation entry points and does not disable interactive provider access when credentials and consent exist. Omit credentials to disable provider use. The job transport uses a 20-second per-attempt timeout and bounded retry policy. RAG defaults to 20 seconds and two retries, with a 35-second retry budget per completion. Multiple calls can exceed a browser deadline. No automatic browser resubmission of uploads.

## Public deployment blockers and prerequisites

- Keep Vite development and preview on loopback. The current frontend accepts a loopback HTTP API only. A future production build needs reviewed same-origin HTTPS routing or an explicit trusted API origin. Configuring CORS alone cannot enable production use. Preserve loopback Host checks until a trusted reverse proxy is designed.
- Terminate HTTPS on trusted infrastructure. Enforce exact origins, trusted proxy headers, HSTS, tested CSP including frame restrictions, nosniff, no-referrer and restrictive permissions on served HTML and API responses. Disable caching of private data and suppress access logs containing identifiers. Vite headers do not transfer to static hosting.
- Require user/session isolation and authorization on every analysis and dependent resource before multi-user access. Protect opaque IDs and downloads. Establish deletion, incident response, retention and external processor policies.
- Add per-client abuse and rate controls, connection and read deadlines, parser isolation, CPU and memory limits, private bounded scratch space, resource monitoring and a graceful shutdown strategy. Avoid multiple uncoordinated workers.
- Freeze and verify Python dependencies and model revisions, review licenses and advisories, enforce trusted images, least privileges, read-only application files, secret injection and restricted egress. Review model cold readiness separately from liveness.
- Revalidate mobile, accessibility, report fonts, HTTPS, consent, proxy configuration and performance under realistic workloads. A local smoke benchmark does not establish service capacity.

These are prerequisites for later work. Containerization alone cannot resolve the access-control and isolation gaps.
