# Local full-stack verification

## Phase 11.2 | Linux and Windows comparison

Use the [isolated replay commands](PHASE_11_2_DOCKER_CONTAINERIZATION_REPORT.md#reproduction). The published port is 8080. The disposable lifecycle project uses 18082. Native browser checks use 8192 and 5292. Run against a dedicated local verification installation. Do not run older commands that write into frozen output directories. Verification needs the Windows development environment and Edge. Normal Docker application startup does not.

## Phase 11.1 | Isolated replays

Use the [Phase 11.1 PowerShell sequence](PHASE_11_1_SECURITY_AND_RELIABILITY_REPORT.md#reproduction) with cached MiniLM. Historical commands below name their original destinations. Do not rerun those entry points directly against frozen artifacts. Use scripts.evaluate111 and scripts.browser73 with --phase111 instead. Keep the original ignored baseline manifest. Run one browser stage at a time on free loopback ports.

## Phase 10 | Reports and browser

Follow the [offline verification sequence](PHASE_10_UI_UX_AND_REPORT_EXPORT_REPORT.md#reproduction). Use the expiry run before the full after run. Preserve the before captures and the original local history manifest. The comparison requires those ignored artifacts.

## Phase 9 | Roadmaps

Run the [offline checklist and commands](PHASE_09_PERSONALIZED_LEARNING_ROADMAP_REPORT.md). The dedicated Edge suite is python -m scripts.browser73 --mode nlp --phase9. It uses cached MiniLM, an isolated local Vite port and controlled provider boundaries. Check outputs/phase9/reports/nlp-browser.json, screenshots and calls.log. Do not run previous benchmark entry points against their original output roots. Use scripts.evaluate9 to replay earlier checks in isolation.

## Phase 8.3 | Local reliability

Run `python -m scripts.browser73 --mode nlp --phase83` in the offline environment. It uses an isolated loopback server pair with provider transport disabled. See [Phase 8.3 verification](PHASE_08_3_REAL_WORLD_GENERALIZATION_REPORT.md#reproduction) for all commands. The historical comparison requires the original ignored baseline files.

## Phase 8.2

Use the [offline verification commands](PHASE_08_2_HUMAN_IN_THE_LOOP_REQUIREMENT_REVIEW_REPORT.md#reproduce) with cached MiniLM. The controlled Edge suite uses ports 8173 and 5273 and writes to outputs/phase82. The --phase82 switch requires --mode nlp. It disables external transport. Do not resume the deferred Phase 8.1.1 Groq suite.

Use the existing Windows environment, cached MiniLM, installed frontend dependencies, Edge, Chrome and Playwright Firefox. Start in the repository root. Keep the API on loopback with one worker. Run status first. Reuse a verified listener or stop it with Ctrl+C in its original terminal. Never terminate an unknown PID. Launch each service in a separate terminal.

~~~powershell
.\scripts\status-local.ps1
.\scripts\start-local.ps1 -Service api
# second terminal
.\scripts\start-local.ps1 -Service web
~~~

Open http://127.0.0.1:5173/ and check http://127.0.0.1:8000/health. Configuration reports server settings. It does not test authentication, reachability or authorize sending anything. Restart the API after changing its environment. In-memory reports expire and disappear on restart.

## Verification sequence

Use a separate PowerShell session without provider credentials. Archive previous phase74 output privately before repeating. The scripts overwrite current summaries and append timing samples. Unit tests isolate rules. Integration tests connect components such as MiniLM and retrieval. End-to-end tests drive a browser through React and HTTP into FastAPI, checking both responses and rendered state. A mock supplies deterministic provider responses without a network request.

~~~powershell
.\.venv\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='0'
$env:CAREERLENS_INTEGRATION='0'
python -m pip check
python -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION='1'
python -m pytest -q -m integration --tb=short
python -m backend.smoke
python -m scripts.quality73
python -m scripts.evaluate73
python -m scripts.evaluate74
python -m scripts.evaluate74 --holdout
Push-Location frontend
npm.cmd run generate
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Pop-Location
python -m scripts.browser73 --mode local
python -m scripts.browser73 --mode controlled --ttl 30
python -m scripts.browser73 --report-only
~~~

The harness owns ports 8173 and 5273. Stop other Vite runs first. Override both with --api and --web if needed. Install missing Firefox with `npx.cmd playwright-core install firefox` from frontend. Review reports/*-browser.json for skipped engines. Controlled runs use Edge with scripted responses, malformed rows, delays and a short expiry. Local mode builds synthetic lab and role files, scans and encrypted PDFs. The legacy smoke expects default servers. Preserve old screenshots by running this from frontend with the default servers active.

~~~powershell
(Get-Content -Raw smoke.mjs).Replace('outputs/phase72/','outputs/phase74/reports/') | node --input-type=module -
~~~

Inspect outputs/phase74/screenshots, reports, performance and failure traces privately. Browser traces can include request bodies. Only use synthetic documents. A failed attempt may leave an old trace or failure image even after a pass. The JSON status is authoritative for the latest run. Report-only rebuilds timing and available extraction summaries from checkpoints without contacting providers.

## Optional live tests | Phase 7.4 development workflows completed

The saved job and resume smoke results are sufficient for closure. Use report-only replay for verification. A new external run requires fresh authorization for its scope.

First obtain explicit permission for each data class. Configure GROQ_API_KEY securely in the backend parent session only. Never put it in VITE variables, command history or commits. Verify quota and inspect scripts/phase73_cases.py and generated fixtures. Run only the separately authorized command. Stop if quota, grounding or privacy checks fail. Keep prior live files in a private archive. The harness refuses to replace existing checkpoints.

~~~powershell
$env:CAREERLENS_LIVE='1'
# Only for approved synthetic short and long jobs
python -m scripts.browser73 --mode live --permission job
# Only with additional permission for synthetic resume context
python -m scripts.browser73 --mode live --permission resume
$env:CAREERLENS_LIVE='0'
python -m scripts.browser73 --report-only
~~~

The browser harness limits logical live calls and checks fixture content. Transport retry attempts can exceed logical calls. Resume mode exercises a preview and explicit approval. Job permission alone never authorizes resume processing. Inspect live/*.json and reports/live-job-browser.json or reports/live-resume-browser.json after each session. The two permission scopes have independent summaries. A separate live length sweep is pending. Do not extrapolate from the controlled bands.
