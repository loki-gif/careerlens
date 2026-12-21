# Phase 11.2 | Local container verification

## Recovery

Read git status -sb and git log -6 --oneline before continuing. Preserve outputs/phase112/baseline/history.json and use existing build cache.

- [x] Verified clean master 25170a857a132cd9f2973550a8c9d42004105883, no remote or project AGENTS.md. Read Phase 11.1 security, operations and regression guidance. Inspected manifests, loader, routes, UI and environment.
- [x] Started stopped Docker Desktop. Linux x86_64, 8 CPUs, 8,004,468,736 bytes memory, about 242 GB free on host, no running containers or pre-existing CareerLens Compose project. Host port 8080 free. Inventoried 1,629 existing outputs.
- [x] Verified revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 via local cache ref and Hugging Face API, matching 11 Git blob or LFS digests. Linux CPython 3.13.13 resolved 58 hashed CPU wheels. Model downloader and allowlisted context in docker/ and .dockerignore.
- [x] Built restricted backend and static UI. Base images pinned by digest. Dockerfiles, backend/container.py, nginx.conf, same-origin client, compose.yaml and .env.example. Cold project builds 419.60 and 87.60 s with base images present, Compose cached build plus healthy startup 53.05 s.
- [x] Validate Compose, security, isolation, offline replay, browser, restart and expiry.
- [x] Compare host and Docker, check historical files, finish documentation and commit.

Checkpoint 9245909 pinned the model and lock. Both services healthy at 127.0.0.1:8080. Native tests 734 + two cached, frontend 56, native PDF suite 12. Checkpoint e3d8801 introduced the services. Host comparison and network-none inference passed. Upgraded both installed pip copies from 26.0.1 to pinned 26.3 after eight initial advisory entries. Scout login unavailable. Final Compose inspection, lifecycle and hashes passed. 785e5b7 fixed the installer and coordinated health checks. 8f76c18 recorded the isolated replays. Missing assets fail closed. All normalized PDF bodies match. The final documentation commit closes this checklist. Next use docker compose ps and scripts.evaluate112 verify to inspect saved results. Do not publish or enable live providers.

## Outcome

Verified local Docker Desktop installation only. See the [deployment guide and five diagrams](DOCKER_DEPLOYMENT_GUIDE.md). No account system, CI, remote, model training, scoring, extraction or RAG prompt change. The API runs one worker on the internal bridge. The only published endpoint is http://127.0.0.1:8080/. The local Vite workflow still uses a separate loopback API. Both Compose services were left running for local review.

## Environment, pins and packaging

Windows Docker Desktop desktop-linux, Engine and client 29.10.1, Compose 5.8.1. The Linux filesystem reported 941 GiB available inside its virtual disk. Host disk headroom is the tighter bound. Initial inspection used docker version, docker compose version, docker info, docker context ls, docker system df, docker ps, port inspection and a project-label check. No unrelated containers, networks, volumes or images were removed or restarted.

The backend uses digest-pinned official Python 3.13.13 slim bookworm. pip resolved the Linux amd64 CPython 3.13 wheels in that base with --dry-run --ignore-installed --only-binary=:all: --report. The input and resolver JSON are preserved under build. Installed versions and wheel hashes are in docker/requirements-linux.lock and docker/pip.lock. torch 2.15.0+cpu comes from the [PyTorch CPU index](https://download.pytorch.org/whl/cpu/torch/). sentence-transformers 6.3.0, transformers 5.27.0, scikit-learn 1.10.0, NumPy 2.5.5, pypdf 7.3.1, python-docx 1.2.0 and ReportLab 5.1.3 retain native versions. The final 59 installed distributions match the locks exactly and pip check passed. No CUDA packages. The base, package metadata, build timestamps and toolchain still matter for byte-level reproducibility.

The [upstream model snapshot](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) matched the existing host cache. Compared upstream Git blob IDs or LFS SHA-256 for all 11 files. Added docker/model.py, docker/model.json and Apache 2.0 license. Build verifies individual digests and includes the upstream card. No model binaries in Git. Eager CPU warmup in backend/container.py requires a normalized 384-dimensional vector and local catalogs. No network model lookup or remote code. Missing model directory in a disposable container returned process exit 1 before serving. Native loading remains lazy.

Node 24 bookworm slim installs from frontend/package-lock.json. The final NGINX 1.30.9 Alpine image contains only runtime components and static assets. No Node runtime, browser secrets, API origin override or source maps detected in served assets. Explicit Docker context allowlist verified via a read-only BuildKit mount. Initial inventory identified nine unnecessary legacy CLI/test modules, now excluded. 91 final context files, all tracked. Configuration and source inventory are recorded under configuration. No raw environment dump or credential-bearing Compose file is required.

## Findings

| Check | Disposition |
| --- | --- |
| Local routing and health | Passed. Actual NGINX /health and /ready, same-origin API, JSON, multipart and PDF. Unapproved origin and Host rejected |
| Rebuild health | Fixed. Existing proxy briefly went unhealthy while the backend was being replaced. Added explicit dependency restart and ten health retries. Recreated both successfully |
| Installer | Fixed active installs. PyPI initially returned eight advisory records for bundled pip 26.0.1. Four GitHub entries and four PYSEC entries can overlap. Updated both installed copies to hash-verified 26.3. Standard library bootstrap payloads and historical base layers are outside the installed package check |
| Advisory coverage | PyPI returned no active entries for the final 59 versions, using public release 2.15.0 for the CPU wheel. npm audit reported zero across 396 dependencies. Docker Scout 1.28.0 required authentication on both images. OS and image-level vulnerability coverage remains incomplete |
| Runtime controls | Passed via inspection and live probes. Backend UID 10001, frontend 101. Both read-only, ALL capabilities dropped, no-new-privileges and no bind or volume mounts. Network isolation tested separately |
| Privacy | Passed sampled checks. No synthetic marker or corresponding analysis ID in logs. No marker in either /tmp. No leftover career upload directory. No API-key variable in runtime environment or image build history. No personal data intentionally used |
| Public hosting | Blocked. No ownership identity, public rate limits, HTTPS ingress or independent document-parser sandbox. Keep opaque IDs private. Logs, swap and downloads are outside physical erasure guarantees |

The installer records include [GHSA-58qw-9mgm-455v](https://github.com/advisories/GHSA-58qw-9mgm-455v), [GHSA-jp4c-xjxw-mgf9](https://github.com/advisories/GHSA-jp4c-xjxw-mgf9), [GHSA-wf93-45jw-7689](https://github.com/advisories/GHSA-wf93-45jw-7689), [GHSA-qwm4-qh6w-59xr](https://github.com/advisories/GHSA-qwm4-qh6w-59xr) and PYSEC-2026-196, 2875, 2876 and 3721. They concern installation behavior. Uploaded files are never installed as packages. See security/python-initial.json and security/python.json.

## Regressions, offline behavior and lifecycle

- Native pytest 734 passed, three opt-ins skipped. Two cached integrations passed separately. Live Groq excluded. Frontend 56 passed, ESLint, TypeScript via npm run build, Vite production build, browser harness syntax and Git whitespace checks passed. Node experimental localStorage warning. No live AI calls.
- Existing Edge matrix replayed through native Vite and the container URL. 21 checks passed per environment with 20 clean axe scans each. Covers PDF upload, alignment, filtering, evidence, requirement change, gaps, local advice, progress, both PDF downloads, JSON, stale plan, expiry, deletion, invalid type, reconnect, mobile and keyboard use. Native provider spies exercised consent reset and preview cancellation. No-key containers verified unavailable dynamic mode and no authorization action on preview. Browser instrumentation blocked no off-origin requests. No accessibility certification.
- Matched native and Linux TXT and DOCX (three groups, one evidence record each) and PDF (12 groups, 16 records). Compared results including priority, candidates, evidence classifications and provenance, alignment and bounds, advice categories and references, resources, tasks, prerequisite order, weekly limits and JSON against source. Numeric comparison allowed 1e-5 absolute and relative for floating-point calculations. Identifiers and timings outside the compared fields vary. No scoring rules changed.
- The Phase 10 PDF evaluation passed 12 synthetic reports and 50 pages on each platform. Browser attachments reopened as well. A first direct text comparison flagged six reports because repeated headers occurred at different line breaks. Checked page header format, report identity, revision and numbering separately. The entire body text agrees after whitespace and running furniture normalization. No source values changed.
- Backend joined only the internal network and had no default route. A local UDP route lookup to a reserved documentation address returned network unreachable without sending a payload. An additional disposable --network none container completed CPU inference, local analysis, rule-based recommendations, schedule, JSON and both PDFs. Setting HF_HUB_OFFLINE alone was not counted as network isolation.
- Dedicated test project on 18082, initial startup 23.80 s, restart to a working proxy 15.97 s. Old ID returned 404 after restart and after recreation. Three-second TTL expired both in API and keyboard browser tests. Confirmed fresh analysis after stop/start. Removed only the disposable project. Default TTL remains 900 s.
- Compared 1,629 original output SHA-256 values including all 1,398 Phase 11.1 historical files. No historical change. No Docker image archives, model weights, browser fixtures or reports committed.

## Measured costs

| Metric | Result |
| --- | ---: |
| Initial backend build, base already pulled | 419.60 s |
| Initial frontend build, bases already pulled | 87.60 s |
| Warm Compose build alone | 2.50 s |
| Initial cached Compose up through health | 53.05 s |
| Final source-trimmed rebuild and forced recreation through health | 35.84 s |
| Final backend warmup including catalog checks | 11.266 s |
| Backend image inspect size | 1,935,495,293 bytes |
| Frontend image inspect size | 102,730,658 bytes |
| Backend sampled maximum | 408.1 MiB, 181.41% CPU |
| Frontend sampled maximum | 6.977 MiB, 1.30% CPU |
| Warm three-string encode median, five calls | 9.99 ms |

Initial per-image builds overlapped. They were first project builds with pre-pulled bases, not a cold machine or a timed repeat after every edit. Cached rebuild measurements reuse BuildKit. The backend includes about 1.2 GiB for the venv and 88 MiB of model assets. Multi-stage build omits installation caches and Linux development tooling. CPU wheels avoid CUDA. Reported image sizes are engine inspect values, not compressed registry transfer sizes.

| Synthetic workload | Native Phase 11.1 median ms | Container proxy median ms | Container P95 and max ms |
| --- | ---: | ---: | ---: |
| Three records | 51.42 | 27.21 | 586.90 |
| 18 records | 121.62 | 84.47 | 101.50 |
| 75 records | 341.44 | 268.73 | 314.21 |

Five samples per workload, nearest-rank P95 equals maximum. A three-client six-request burst completed two and rejected four with BUSY, zero unexpected failures. 6.48 completions/s vs 10.67 previously. Native TestClient and the loopback TCP proxy differ. Docker uses two CPU threads and a warmed model, native used three Torch threads. Windows virtualization, filesystem caching, background contention and proxy overhead were not individually isolated. Prior model initialization 6.60 s and process peak working set 578.1 MiB are different measures from container startup and sampled Docker stats. Resource limits confirmed at two CPUs and 2 GiB backend, half a CPU and 128 MiB frontend, PID limits 128 and 32, /tmp 128 and 16 MiB. Measurements are local observations, not production sizing.

## Reproduction

Normal startup requires Docker Desktop only. See [guide](DOCKER_DEPLOYMENT_GUIDE.md). Verification additionally requires the existing Python venv, cached native model, local frontend dependencies, Node and Edge. Run PowerShell from the project root. Use an isolated test checkout and keep ports free. Preserve existing baseline/history.json. A fresh inventory cannot replace an absent historical baseline.

```powershell
$p = ".venv/Scripts/python.exe"
$o = "outputs/phase112"
$env:HF_HUB_OFFLINE = "1"
$env:PYTHONUTF8 = "1"
$env:CAREERLENS_LIVE = "0"
Remove-Item Env:GROQ_API_KEY,Env:CAREERLENS_INTEGRATION -ErrorAction SilentlyContinue
docker version
docker compose version
docker info
docker context ls
docker system df
docker ps
docker compose config --quiet
docker compose up --build -d --wait --wait-timeout 180
docker compose ps
docker compose exec -T backend python -m pip check
docker compose exec -T backend python -m pip list --format=json --disable-pip-version-check > "$o/configuration/packages.json"
& $p -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION = "1"
& $p -m pytest -q -m integration --tb=short
Remove-Item Env:CAREERLENS_INTEGRATION
Push-Location frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
npm.cmd audit --json --fetch-retries=0
node --check e2e.mjs
node --check phase10.mjs
Pop-Location
& $p -m scripts.container112 context
& $p -m scripts.container112 inspect
& $p -m scripts.container112 dependencies
& $p -m scripts.container112 missing
& $p -m scripts.profile112
& $p -m scripts.evaluate112 native
& $p -m scripts.evaluate112 docker
foreach ($stage in "security","expiry","after") {
    $ttl = if ($stage -eq "expiry") { 3 } else { 900 }
    & $p -m scripts.browser73 --mode nlp --api 8192 --web 5292 --phase112 $stage --ttl $ttl
}
& $p -m scripts.evaluate112 security
& $p -m scripts.evaluate112 after
& $p -m scripts.container112 lifecycle
& $p -m scripts.evaluate112 verify
git diff --check 25170a8 HEAD
git status -sb
```

Individual initial builds used docker build --progress plain -t careerlens-backend:local -f backend/Dockerfile . and the corresponding frontend command. Cached build was measured with docker compose build. A metadata-only rebuild changed image tags before inspection. Recreating the dedicated project with docker compose up --build -d --force-recreate --wait --wait-timeout 180 aligned running image IDs with current tags. This command clears sessions. The profiler no longer rebuilds during measurement. Docker Scout attempts used docker scout cves --format sarif with local://careerlens-backend:local and local://careerlens-frontend:local. Neither produced an authenticated scan.

## Evidence and handoff

Ignored outputs/phase112 contains baseline/history.json, build logs and timings, configuration/context/files.txt, runtime package inventory, security/inspect.json, security advisory data, offline/lifecycle.json, offline/none.json, performance/proxy.json, performance/stats.json, browser/{native,docker}, reports/{native,docker}, regression logs and diagnostics/results.json. The original baseline was computed using scripts.audit111.history with ROOT redirected to outputs/phase112 before implementation.

New deployment files include both Dockerfiles, compose.yaml, .dockerignore, backend/container.py, frontend/nginx.conf and docker model, licensing and dependency files. The frontend API adapter selects the page origin in production. Browser and evaluation changes live in frontend/e2e.mjs, frontend/phase10.mjs and scripts/{browser73,container112,evaluate112,profile112}.py. Updated .env.example, README, status, testing, security and deployment guidance.

Local acceptance passed. Image advisory scanning remains incomplete. Phase 11.3 planning requires separate authorization and a fresh publication review. No GitHub or CI actions were performed.
