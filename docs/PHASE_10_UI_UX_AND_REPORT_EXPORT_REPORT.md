# Phase 10 | Product design and private reports

## Checklist

- [x] Baseline c26042b on clean master, no remotes or tracked AGENTS.md. Hash 1,206 files, run regression and capture nine screens at five widths.
- [x] Establish shared typography, navigation, input flow and visual hierarchy.
- [x] Improve score interpretation, tracking, review, filters and actions.
- [x] Add local PDF generation with privacy and version checks.
- [x] Connect both export workflows and verify content, pagination and failures.
- [x] Run regression, browser, accessibility and integrity checks. Publish guides.

Baseline 701 offline passes and three skips, two cached MiniLM passes, 52 UI passes. The original screens placed diagnostics above scores, gave all outcomes similar styling, lacked method and review filters and offered JSON alone. Preserve current calculations, editing, local analysis and separate external consent.

## Scope and checkpoints

Started at c26042b88e9640af1dd85f0156f0aa3f57dbfa17. No applicable AGENTS.md was found. The visual baseline was captured against the initial application before interface changes. Local commits 47276c6, 78b433d, 8c0c47c and 78a83fb cover the interface foundation, dashboard and related screens, server reports and browser integration respectively. The documentation commit closes Phase 10. Use git log -5 --oneline to identify it. No core src changes or score adjustments. No account, persistence, deployment or provider work.

See the [design audit by screen](CAREERLENS_DESIGN_SYSTEM.md), [workflow diagram](USER_WORKFLOW_GUIDE.md) and [PDF architecture and contract](PDF_REPORT_GENERATION_GUIDE.md). The design keeps named outcomes and uncertainty visible, with details available on demand. Existing JSON downloads remain separate from PDF disclosure settings.

## Acceptance and regression

| Area | Status | Evidence |
| --- | --- | --- |
| Python | Passed with opt-ins skipped | 713 passed, 3 skipped, 0 failed in 11.77 s. Two cached integrations then passed in 8.37 s. Live provider excluded. pip check clean |
| Report tests | Passed | 12 of the 713, also replayed separately. Identity, revision, content, stale advice, version changes, 16 KiB limit, TTL, deletion, concurrent updates, privacy, literal text and safe failures |
| React | Passed | 56 of 56 in 7.35 s. Type check, lint and production build passed. Node warned about experimental localStorage availability during tests |
| Core correctness | Passed within existing suite | Existing alignment, review, recalculation, recommendations, progress and JSON regressions. No diff in src |
| Responsive | Passed in Edge | 45 baseline and 50 updated captures at 1920, 1440, 1024, 768 and 375 CSS pixels. No document overflow at capture |
| Accessibility | Passed automated checks | 18 baseline and 20 updated axe scans at 1440 and 375, zero violations. Keyboard Enter, Tab containment and Escape exercised. Visible focus, reduced motion and text chart values retained |
| Downloads | Passed | Both Edge attachments opened with expected titles, six alignment pages and four roadmap pages. Synthetic report evaluation below |
| Privacy | Passed tested boundaries | Zero recorded job or advice calls. HTTPS guard during evaluation. No-store, safe filenames, no deadline refresh, strict options and selective inclusion tested. No provider key needed |
| Integrity | Passed | 1,206 historical files matched by path and SHA-256, generated OpenAPI matches app. No historical rewrites |
| Extended verification | Unverified | Screen readers, physical devices, cross-browser parity, tagged PDF accessibility, all languages and high concurrency |

All 15 requested Edge scenarios passed. The after run exercised upload, overview, both priority filters, related evidence, local recommendations, private defaults, alignment download, four-week planning, completed progress, roadmap download, atomic revision, updated gaps, stale plan blocking and mobile use. A separate three-second TTL run attempted keyboard export after expiry. Deleted sessions and actual report failure were also tested through the API.

## Report evaluation

The offline TestClient used fictional documents with local extraction and cached embeddings. pypdf and PDFium opened 12 files comprising 50 pages. Every page had A4 dimensions, header, correct page number, body text and bounded glyphs. The evaluation checked summary values, counts, priority and outcome text, evidence references, recommendation availability, weekly hour totals and resource checks against current data. Revision 1 cleared old advice and rejected the previous roadmap. Private titles and study notes were checked using synthetic markers.

| Synthetic output under outputs/phase10 | Pages | Request ms |
| --- | ---: | ---: |
| alignment_reports/support.pdf | 5 | 39.00 |
| alignment_reports/private.pdf | 4 | 19.26 |
| alignment_reports/advice.pdf | 5 | 22.41 |
| alignment_reports/revised.pdf | 4 | 18.28 |
| alignment_reports/devops.pdf | 6 | 24.26 |
| alignment_reports/data.pdf | 3 | 13.47 |
| alignment_reports/empty.pdf | 1 | 11.85 |
| alignment_reports/unresolved.pdf | 2 | 13.13 |
| alignment_reports/unicode.pdf | 2 | 12.56 |
| alignment_reports/long.pdf | 6 | 24.02 |
| roadmap_reports/support-plan.pdf | 4 | 20.20 |
| roadmap_reports/devops-plan.pdf | 8 | 26.01 |

The detailed support example has 12 active requirements, 13.64% assessable alignment, 42.31% coverage and 5.77% to 63.46% bounds. Its minimal version removes evidence statements and job excerpts. Both plans use five hours per week over four or twelve weeks with one completed session. These are fictional examples. The percentages describe the fixture only.

Visual inspection of selected first, interior and ending renders identified cramped counts. The revised priority table and plan detail pages were checked again. Character bounds cannot establish perfect typography or detect every awkward split. Text can continue onto another page. Unsupported fonts and documents exceeding 160 pages can fail safely. Use JSON if necessary. Free text may retain personal details despite pattern masking. Keep this capability-based local API private.

## Performance and artifacts

Single Windows Edge development run, no service-level claims. Ready 627 ms. First analysis to overview 6,427 ms including 6,072 ms model lookup. API result to heading 93 ms. Submit through first visible Recharts surface 6,812 ms including backend time. Navigation 60 to 156 ms rounded. Two priority selections 61 ms, related evidence selection and expansion 82 ms, generate through roadmap controls 105 ms. Download action to browser save 343 ms for alignment and 149 ms for roadmap. A different warm mobile input reached overview in 123 ms. Production JS entry 414.63 kB (129.90 gzip), lazy contribution chunk 359.76 kB (104.63 gzip). No new client dependency. PDF generation uses a process lock and is intended for local use.

Ignored files under outputs/phase10 include baseline/history.json, screenshots/{before,after}/{start,privacy,overview,requirements,evidence,review,gaps,advice,roadmap}-WIDTH.png, after/export-WIDTH.png under screenshots, design page renders, evaluation/pdf.json, performance/nlp.jsonl, reports/*-browser.json, reports/browser-*.pdf, test logs and diagnostics/verification.json. Timings append across runs. Review the last ready block. The original comparison requires local artifacts. Never recreate before images from the redesigned application.

## Reproduction

In PowerShell at repository root with the existing venv, cached MiniLM, installed frontend packages, Playwright and Edge. Install requirements-dev.txt and run npm.cmd ci in frontend only when provisioning. Keep the harness ports free. These commands rewrite current Phase 10 results, leaving prior phases untouched.

```powershell
$p = '.venv/Scripts/python.exe'
$env:CAREERLENS_LIVE = '0'
$env:HF_HUB_OFFLINE = '1'
$env:PYTHONUTF8 = '1'
Remove-Item Env:GROQ_API_KEY,Env:CAREERLENS_INTEGRATION -ErrorAction SilentlyContinue
& $p -m pip check
& $p -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION = '1'
& $p -m pytest -q -m integration --tb=short
Remove-Item Env:CAREERLENS_INTEGRATION
Push-Location frontend
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Pop-Location
& $p -m scripts.evaluate10
& $p -m scripts.browser73 --mode nlp --phase10 expiry --ttl 3
& $p -m scripts.browser73 --mode nlp --phase10 after
& $p -m scripts.verify10
git diff --check c26042b HEAD
git diff --name-status c26042b HEAD
```

## Change inventory and handoff

- Backend app main and store integrate new reports.py and pdf_layout.py. Requirements API and dev pins, OpenAPI, generated schema and API inventory changed. New tests/api/test_pdf10.py.
- Frontend src App, App.test, New, Recommendations, Review, Roadmap, Views, api, schema, style and ui changed. Added ReportDownload. Extended e2e.mjs and scripts/browser73.py with new frontend/phase10.mjs, scripts/evaluate10.py and scripts/verify10.py.
- Added this report and three linked guides. Updated README, project status, API contract, full-stack testing, roadmap user guide and RAG architecture.

The local baseline is ready for a separately authorized planning review. Keep Phase 11 unstarted. Before broader sharing assess access controls, privacy review, assistive technology, PDF language coverage and deployment constraints.
