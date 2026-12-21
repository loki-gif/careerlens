# CareerLens with Docker Desktop

This is a single-user, local deployment. Docker packages the existing application, CPU libraries, PDF tooling and trusted encoder so a developer can run it without installing Python or Node on the host. It does not create accounts or isolate one user's analyses from another.

## Windows quick start

Install Docker Desktop with Linux containers on x86-64. Start Desktop. Use PowerShell in the checkout. Keep port 8080 free. The first build needs access to Docker Hub, npm, PyPI, the PyTorch CPU wheel host and Hugging Face. No API key is needed.

```powershell
Set-Location "C:\Users\redba\OneDrive\Desktop\CareerLens"
docker version
docker compose version
docker compose config --quiet
docker compose up --build -d
docker compose ps
Start-Process "http://127.0.0.1:8080/"
```

The first build may take several minutes on a slow connection. Wait until both containers are healthy. The API has no published port. Run without -d for attached logs. Starting the application requires no Groq credentials. Do not mount personal documents or the host model cache.

```powershell
Invoke-RestMethod http://127.0.0.1:8080/health
Invoke-RestMethod http://127.0.0.1:8080/ready
Invoke-RestMethod http://127.0.0.1:8080/api/v1/configuration
docker compose logs -f
docker compose logs -f backend
docker compose restart backend
docker compose down
```

Run log commands individually and press Ctrl+C to stop following. Restart and down discard temporary analyses. Export first. Down applies to this Compose project only. Images and build cache normally remain. For an already built checkout use docker compose up -d --no-build --wait. A Docker build may need registry access even with local layers.

## System architecture

```mermaid
flowchart LR
    C[Browser on this computer] -->|127.0.0.1 port 8080| F[NGINX and React]
    F -->|Internal bridge| B[FastAPI single worker port 8000]
    B --> D[PDF DOCX TXT and local NLP]
    D --> M[MiniLM CPU and evidence assessment]
    M --> S[Temporary memory store]
    S --> A[Advice roadmap and exports]
    A --> F
```

Only NGINX joins the publishing bridge. The internal network gives the backend no default outbound route. The frontend container can have outbound network access. No private API key is passed to either service. The default deployment deliberately cannot call external AI. The existing separately authorized external modes remain available in native development. Setting a host key alone cannot enable container egress.

## Build graph

```mermaid
flowchart TD
    PY[Digest pinned Python slim] --> W[Download allowlisted model files and verify SHA-256]
    PY --> T[Hash pinned pip]
    T --> P[Linux wheel lock and pip check]
    P --> R[Runtime with venv and selected repository files]
    W --> R
    N[Digest pinned Node] --> L[npm ci from package-lock]
    L --> V[TypeScript and Vite build]
    V --> G[Digest pinned NGINX with static dist only]
```

Backend targets CPython 3.13.13 Linux amd64 on Debian bookworm. The Linux wheel lock was resolved in this image, keeping the verified application pins and selecting a direct, hashed manylinux CPU wheel for torch 2.15.0+cpu. The independent installer lock covers pip. No Windows binaries, CUDA distribution, pytest or PDFium test renderer are required at runtime. The frontend uses Node 24 only for compilation. Runtime NGINX serves Inter fonts from the build. React uses hash routing. Unknown static paths return 404. Native Vite remains available separately as described in [deployment readiness](DEPLOYMENT_READINESS.md).

## Request flow

```mermaid
sequenceDiagram
    participant U as Browser
    participant N as NGINX
    participant B as FastAPI
    U->>N: Same origin multipart POST /api/v1/analyses
    N->>B: Stream body and preserve Host and Origin
    B->>B: Admission, validation, inference and retention
    B-->>N: No-store JSON
    N-->>U: Analysis and opaque ID
    U->>N: Request export with current revision
    N->>B: Forward method, path and query
    B-->>U: JSON or PDF via NGINX
```

NGINX resolves backend via Docker DNS. Connection, send and response timeouts are 5, 35 and 245 seconds. The client deadline defaults to 240 seconds. Proxy buffering is off in both directions. Cookies and authorization headers are stripped. The proxy accepts up to 11 MiB total to fit two 5 MiB files and multipart overhead. The API enforces smaller field, document and JSON budgets. Revisit both layers before increasing file limits. The production bundle uses window.location.origin. The native Vite server uses VITE_API_URL.

## Model initialization

```mermaid
flowchart LR
    A[Read image model directory] --> B[Local only and remote code disabled]
    B --> C[Encode readiness text on CPU]
    C --> D{One normalized 384 dimensional vector?}
    D -->|Yes| E[Check taxonomy guidance and learning catalog]
    E --> F[Reuse encoder for application requests]
    D -->|No| X[Abort startup]
```

The image includes [all-MiniLM-L6-v2 at the verified revision](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41). The original cache ref, upstream revision, Git blob IDs and SafeTensors LFS digest were compared before recording SHA-256 in docker/model.json. docker/model.py fetches only the 11 listed files. The upstream model card and Apache 2.0 license accompany the unmodified model under /opt/minilm. Retain license and applicable attribution notices on redistribution and identify any future modifications. Never substitute arbitrary pickle weights. Changes to the upstream revision require a new manifest and comparison replay.

## Health lifecycle

```mermaid
stateDiagram-v2
    [*] --> BackendStarting
    BackendStarting --> Failed: missing model or invalid assets
    BackendStarting --> Ready: warmup and data checks pass
    Ready --> FrontendStarting: backend healthy
    FrontendStarting --> Serving: static index and proxied ready succeed
    Serving --> BackendStarting: backend restart loses sessions
    Serving --> Stopped: compose down
```

The container entry point warms the model before Uvicorn accepts requests. /health is liveness. /ready indicates successful startup checks, without rerunning embeddings. A model load failure prevents serving either endpoint. Backend startup grace is 90 seconds. NGINX tolerates ten consecutive failed probes during cold starts. Explicit Compose updates of the backend trigger a dependent restart. NGINX checks both its root page and proxied readiness. Docker reports unhealthy status but no automatic restart policy is enabled. A readiness check cannot predict whether the next request fits the admission or memory budget.

## Resource and privacy controls

| Control | Backend | Frontend |
| --- | --- | --- |
| CPUs | 2 | 0.5 |
| Memory | 2 GiB | 128 MiB |
| PID cap | 128 | 32 |
| Temporary /tmp | 128 MiB | 16 MiB |
| UID | 10001 | 101 |

Both services use read-only root filesystems, bounded noexec temporary mounts, no additional swap allowance, dropped capabilities and no-new-privileges. No application volume is configured. NGINX writes its PID and scratch paths in /tmp. Python uses /tmp for upload and library scratch space. Model files stay read-only. Docker local logs rotate at two 2 MiB files per service. Logging and OS memory behavior cannot guarantee forensic erasure.

Use one worker only. The 900-second deadline, 20 records, 32 MiB serialized store and two admission slots apply to this process. Multiple workers would disagree on session state and consent. Downloads persist on the user's device. Keep opaque IDs private. See [security boundaries](SECURITY_AND_PRIVACY.md).

## Configuration and troubleshooting

Compose reads the shell and optional ignored root .env. Use only the settings needed from [.env.example](../.env.example). Do not place credentials in frontend variables or share rendered configuration or inspection dumps.

- For a port conflict run Get-NetTCPConnection -LocalPort 8080. Set $env:CAREERLENS_PORT = "8088" and rerun docker compose up -d --wait. Open http://127.0.0.1:8088/. Do not terminate unrelated listeners.
- If the Linux engine is unreachable, run docker desktop status, docker desktop start, docker context ls and docker info. Verify Linux mode and allocate adequate resources. The measured machine exposed eight CPUs and about 7.5 GiB to Docker.
- For model download failures check build reachability and hashes. Retry docker compose build backend with cache. Do not disable TLS or integrity validation. Missing assets at startup require rebuilding the image.
- For resource problems inspect docker stats --no-stream and docker compose logs backend. A BUSY or STORE_FULL response calls for fewer requests, smaller files, deleting a retained analysis or waiting for expiry. Adjust CAREERLENS_BACKEND_MEMORY or CAREERLENS_BACKEND_CPUS conservatively. Keep one worker. Under severe pressure an OS-level kill can discard sessions.
- For stale results refresh or resubmit after restart. Readiness may take tens of seconds. Avoid repeated uploads while a request is pending.
- For an image or dependency refresh update the digest or lock in review, rerun Linux pip check, offline verification and the native comparison. Never prune unrelated Docker resources.

Public hosting requires separate access controls, parser isolation, HTTPS, ingress controls, privacy review and a complete image audit. This deployment intentionally accepts only loopback browser hosts.
