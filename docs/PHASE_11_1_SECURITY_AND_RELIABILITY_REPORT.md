# Phase 11.1 | Security and reliability

## Recovery checklist

Run git status -sb and git log -5 --oneline to identify the latest local checkpoint. Preserve outputs/phase111/baseline/history.json. No live AI, remote, storage or container work.

- [x] Audited clean master b75afcf6dba1ac32f9eb5694a3e40256d21f7b36. No AGENTS.md, remotes or cancelled storage changes found. Inspected previous reports, API, frontend, providers, manifests, startup and privacy controls.
- [x] Fingerprinted 1,398 existing outputs. Isolated baseline 713 passed, 3 skipped, cached integrations 2 passed, UI 56 passed. npm audit reported zero. Added scripts/audit111.py for integrity, history and package checks.
- [x] Bound upload expansion, slow request bodies, shutdown retention and browser response policies. Verify with synthetic tests.
- [x] Verify consent, adversarial inputs, export freshness and browser recovery.
- [x] Run regression replays, resource benchmark, dependencies, integrity and final review.

Checkpoint 0e6cc5e recorded baseline. Backend, provider guards, regenerated schema and tests/api/test_security111.py passed 106 API tests with one optional skip. PyPI returned zero active findings for 85 packages. No secret patterns across 528 history blobs. Checkpoint e0f8c3c hardened the API. Browser harness and frontend changes passed 21 Edge scenarios, 20 axe scans, lint, type checking, production build and 56 UI tests. Offline replays matched historical metrics. Checkpoint 98963b3 isolated browser and benchmark replays. Final review adds retry interruption coverage, configuration and guides. For verification from this state run python -m scripts.verify111 with local artifacts. Stop before Phase 11.2.

Initial findings. Existing controls already include pre-parser admission, a bounded store, secure random IDs and periodic purge. Missing explicit shutdown clear, no body deadline, PDF text limited after a second parse, DOCX limits based on aggregate size without ratio checks. Anonymous public exposure remains blocked.

## Findings and disposition

The API remains a single trusted workstation application. See [security diagrams and threat model](SECURITY_AND_PRIVACY.md) and [Windows startup and hosting prerequisites](DEPLOYMENT_READINESS.md).

| Area | Result | Evidence and remaining risk |
| --- | --- | --- |
| File handling | Fixed and passed | Existing signature, extension, generated path, encoding and archive checks retained. Explicit ZIP count and ratio budgets. One strict PDF parse, cumulative decoded content and incremental text budgets. Oversize fixtures use reduced limits. Decoder allocation can precede checks |
| Slow input and overload | Fixed and passed | Total receive deadline, 408, immediate BUSY on admission failure and explicit media type errors. Outstanding work can finish after client cancellation |
| Expiry and restart | Fixed and passed | Shutdown clears entries, periodic purge and fixed TTL retained. No physical erasure guarantee |
| Authorization | Fixed and passed within local model | Preview bound to a random entry nonce and current contexts. Provider transport checks the current entry before each RAG send. Mock timeout followed by replacement allowed exactly one mock send and returned 409. Already dispatched requests cannot be recalled |
| Untrusted input | Passed synthetic tests | Six instruction variants withheld before generation. Nonce replay rejected after publication. Invalid category, unsupported highlight reference, factual invention and malformed responses covered by existing tests. Injection immunity unverified |
| Browser | Fixed and passed | Vite and API header policy, explicit origins and no referrer for fetch. JSON uses revision and fixed filename. Stale PDFs and plan versions remain rejected. JSON includes private details |
| Access control | Unresolved for public use | No accounts or user isolation. Knowledge of an ID grants local access. No per-user quotas or public ingress controls |
| Dependency posture | Passed scoped checks | No advisory findings returned for installed versions. Future revisions, transitive provenance and model content not guaranteed |
| Persistence, live AI and deployment | Not applicable | Excluded by scope. No database, remote, deployment or live provider run |

### Test matrix coverage

- 1–7. Existing API invalid file, limits, unreadable PDF and cleanup cases plus new DOCX count and ratio, PDF page, stream and character caps.
- 8–16. Invalid input, request media and JSON, review validation, expiry, concurrent reports, revision replacement, stale plan and stale advice suites under tests/api.
- 17–25. Job consent, approval, model change, cross-analysis and lifecycle spies, six instruction abstentions, reference validation, malformed JSON, provider retry and timeout tests. Job extraction and RAG have separate permissions. Simulated errors are test conditions, not observed attacks.
- 26–29. Fixed capacity and byte limit, one-slot contention, disconnected upload, timed-out receive, temporary directory cleanup, store clear and log redaction tests.
- 30–35. Report option tests and replay, literal controls, filenames, current revision, new store after restart, blocked model and provider configurations. Browser storage checks cover application use during the scenarios.

### Audit evidence

The project environment used Python 3.13.13 on Windows 11 with 12 logical CPUs. pip check passed. pip-audit was not installed. scripts.audit111 queried [PyPI version metadata](https://docs.pypi.org/api/json/) for 85 installed distributions. All responded and none listed an active advisory. npm audit against the frontend lockfile reported 396 dependencies and zero vulnerabilities. No forced upgrades. Python manifests combine ranges with API pins. The frontend uses a lockfile but some manifest selectors float. Freeze the full Python environment, model and frontend toolchain before producing a release. The advisory queries used package metadata only.

The initial local scan inspected 528 reachable Git blobs without printing matches. Zero filename or credential pattern flags. This is a heuristic scan of reachable objects, not proof that every historical text is free of PII. The review did not identify a credential requiring rotation. Ignore checks covered .env, local overrides, frontend secrets, uploads, outputs and private caches. The new root .env.example contains no secrets. No user changes were discarded.

## Results

| Suite | Measured outcome |
| --- | --- |
| Offline Python | 734 passed, three opt-in skips, zero failed, 20.27 s. Includes 21 additional cases versus baseline |
| Cached MiniLM | Two passed separately, 13.06 s, before adding the final mock-only retry test |
| Frontend | 56 passed, zero failed, 9.74 s. Node experimental localStorage warning. ESLint, TypeScript via build and Vite production build passed |
| Browser | Microsoft Edge 15 original and six new scenarios passed. 20 automated axe scans clean. No claim of accessibility certification |
| Local replays | Existing development, holdout and retrieval metrics exactly matched. Seven revision checks, ten roadmap cases, 12 PDF files and 50 pages |
| Integrity | 1,398 outputs matched SHA-256 including 1,206 pre-Phase-10 files. OpenAPI matched runtime schema |
| External AI | Zero live requests. Browser job and RAG spy logs empty. Replay and benchmark HTTPS guards recorded zero calls. Mocked provider tests intentionally simulate calls |

New Edge coverage includes a simulated failed health request and reconnection, invalid file feedback, job edit clearing authorization, revision-aware JSON download with source score comparison, external preview cancellation and explicit delete followed by a 404. Original scenarios include local NLP, evidence and gaps, editing and invalidation, recommendations, progress, PDF downloads, mobile and keyboard expiry. The unavailable case used browser request interception. Server restart was tested with a new application instance.

The 24 development descriptions produced 75 hits from 76 expected groups, 73 strict. The 16 holdout descriptions produced 40 hits from 40 expected, 39 strict. Retrieval returned ten relevant results with zero false support. The Phase 8.3.1 fixture retained seven unresolved, four no-evidence and one mention-only group. Scoring, thresholds and evidence-alignment/v1 are unchanged. Roadmap development and holdout retained 24/24 and 13/13 expected objectives across 44 tasks. Regression checks covered budgets, prerequisite order, evidence IDs, catalog resources and progress. PDF text and page bounds passed the existing checks. Synthetic outcomes do not measure general hiring suitability.

## Performance

One local TestClient process, three Torch threads, cached weights, five sequential samples per workload, synthetic TXT. Import through first health response 6,578.55 ms. First model initialization 6,598.74 ms. The cache recorded one miss. No intentional warmup before the first small analysis. Timings include local middleware but exclude an actual TCP hop. Columns are median / nearest-rank p95 in milliseconds. At n=5 p95 equals maximum. Timed substeps overlap and should not be added.

| Stage | Small 3 requirements, 3 records | Medium 12, 18 | Large 12, 75 |
| --- | --- | --- | --- |
| Local job extraction | 1.01 / 44.52 | 2.52 / 3.39 | 2.25 / 4.10 |
| Warm model encode calls combined | 34.06 / 46.28 | 97.84 / 109.86 | 297.75 / 481.24 |
| Matching including assessment | 35.33 / 68.81 | 102.52 / 115.01 | 311.92 / 498.11 |
| Evidence assess calls | 0.11 / 1.92 | 0.48 / 0.58 | 1.83 / 2.30 |
| Scoring | 0.13 / 0.21 | 0.39 / 0.46 | 0.44 / 0.54 |
| End-to-end analysis | 51.42 / 314.13 | 121.62 / 133.23 | 341.44 / 532.22 |
| Local advice | 25.21 / 177.76 | 35.16 / 40.61 | 43.59 / 73.34 |
| Roadmap | 5.69 / 9.73 | 6.39 / 6.52 | 5.20 / 7.42 |
| JSON | 4.35 / 6.72 | 5.98 / 6.54 | 6.03 / 7.13 |
| Alignment PDF | 25.69 / 49.85 | 28.13 / 31.30 | 23.13 / 33.16 |

Resume sizes 223, 1,244 and 5,118 characters. Job sizes 99, 337 and 337. A six-request burst from three clients against two slots yielded two completed analyses, four immediate BUSY rejections, zero other failures and 10.67 completed requests/s. Successful median 180.40 ms and maximum 183.95 ms. Approximate process peak working set 578.1 MiB. Neither maximum supported size nor sustained production capacity was tested.

## Reproduction

PowerShell at repository root with cached weights, existing venv and installed Edge and frontend dependencies. Keep prior evaluation files available. The original manifest was measured before implementation. Only use the exclusive baseline command on an untouched copy without an existing manifest. Run the following sequentially. The advisory step contacts PyPI and npm with dependency metadata only.

```powershell
$p = '.venv/Scripts/python.exe'
$o = 'outputs/phase111'
$env:HF_HUB_OFFLINE = '1'
$env:PYTHONUTF8 = '1'
$env:CAREERLENS_LIVE = '0'
Remove-Item Env:GROQ_API_KEY,Env:CAREERLENS_INTEGRATION -ErrorAction SilentlyContinue
# First baseline only, never replace an existing manifest
if (!(Test-Path "$o/baseline/history.json")) { & $p -m scripts.audit111 baseline }
& $p -m scripts.audit111 secrets
& $p -m scripts.audit111 packages
& $p -m pip check
& $p -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION = '1'
& $p -m pytest -q -m integration --tb=short
Remove-Item Env:CAREERLENS_INTEGRATION
Push-Location frontend
npm.cmd audit --json --fetch-retries=0
npm.cmd test
npm.cmd run lint
npm.cmd run build
node --check e2e.mjs
node --check phase10.mjs
Pop-Location
& $p -m scripts.evaluate111 benchmark
& $p -m scripts.evaluate111 replay
foreach ($stage in 'security','expiry','after') {
    $ttl = if ($stage -eq 'expiry') { 3 } else { 900 }
    & $p -m scripts.browser73 --mode nlp --api 8191 --web 5291 --phase111 $stage --ttl $ttl
    if ($LASTEXITCODE) { throw "Browser failure in $stage" }
    Copy-Item "$o/browser/reports/calls.log" "$o/browser/$stage-calls.log"
}
& $p -m scripts.verify111
git diff --check b75afcf HEAD
git diff --name-status b75afcf HEAD
git status -sb
```

Outputs under outputs/phase111 include baseline/history.json, dependencies/{pypi,npm}.json, privacy/history.json, security/api.log, performance/bench.json, browser/screenshots, browser/reports, regression/checks.json, regression/pdf, regression/final.log and diagnostics/verification.json. No generated output belongs in source control. A new checkout without local historical artifacts cannot independently establish the original hash comparison.

## Handoff

The commit sequence covers scripts/audit111.py and this report, backend/app document, settings, middleware, main, store, recommendation and PDF code, transport and recommendation filtering under src, API tests and generated contracts, frontend App, API adapter and Vite headers, browser harness and evaluation scripts. Final changes add configuration, ignore rules, retry coverage, READMEs and security and operations documentation. Use git diff --name-status b75afcf HEAD for the precise inventory.

Local acceptance passed subject to the listed limitations. No blocked regression suite. Phase 11.2 may be considered separately for isolated local packaging after reviewing limits, trusted model distribution, dependencies and access boundaries. Public hosting remains blocked. No container work started.
