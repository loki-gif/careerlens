# Phase 7.2 | Local browser workspace | 15 December 2026

## Scope

Started with a clean master at fd2dafe. Reviewed the backend routes, contracts, error handling, preview validation, upload limits, retention, API tests, OpenAPI snapshot and earlier phase reports. No source changes to Python, CLI, benchmarks or server policy. Added frontend/, docs for architecture, design and verification, root setup and status links and generated-artifact exclusions. Source and public generated types belong in Git. Screenshots, private exports, model caches, installations and build output stay outside Git.

## Design and implementation

See [component and data flow](FRONTEND_ARCHITECTURE.md), [tokens and accessibility](DESIGN_SYSTEM.md), [startup and checks](../frontend/README.md). A responsive navigation shell holds five report views, a new analysis workspace and privacy settings. The API handles all matching and scoring. The UI exposes alignment and uncertainty, review filters, member constraints, contribution ranges, prioritized gaps, exact sources, guidance and the latest recommendations. Confirmation gates copying of verbatim cited highlights. Job extraction consent is reset on input changes. Resume approval requires local preview, explicit consent and a matching token. A stale token requires new review. No provider call is automatically retried. JSON export and destructive confirmation use the real endpoints.

Version checks used Node 26.15.0 and npm 11.21.3. The lockfile resolves React 19.3.1, Vite 8.4.3, TypeScript 5.9.3, Tailwind 4.3.5, Radix Dialog 1.3.4, Lucide 1.91.0, React Router 7.18.7, TanStack Query 5.108.7, Recharts 3.11.3 and openapi-typescript 7.13.0. TypeScript 6 conflicted with the generator's peer range. Selected 5.9.3 without bypassing dependency checks. Used local Inter Variable and original SVG artwork.

## Regression and build results

| Command | Outcome |
|---|---|
| python -m pytest -q --tb=short | 412 passed, 3 skipped, 0 failed in 12.59 s |
| python -m pytest -q -m integration --tb=short | 2 passed, 413 deselected, 0 failed in 18.44 s |
| npm.cmd run generate | Generated frontend/src/schema.ts from docs/openapi.json |
| npm.cmd test | 31 passed, 0 failed, 0 skipped in 5.25 s and again in 33.99 s after a clean install |
| npm.cmd run typecheck | Strict compilation passed |
| npm.cmd run lint | ESLint passed |
| npm.cmd run build | Production build passed. Initial JS 372.34 kB, gzip 118.31 kB. Lazy chart JS 359.76 kB, gzip 104.63 kB. CSS 15.26 kB, gzip 4.78 kB |
| npm.cmd run smoke | Real browser and API walkthrough passed |

Python runs used HF_HUB_OFFLINE=1 and CAREERLENS_LIVE=0. CAREERLENS_INTEGRATION was 0 then 1. Existing integration tests exercised cached MiniLM. The CLI implementation remains unchanged. python -m src.cli --resume tests/api/synthetic.txt --job tests/api/synthetic.txt --format json exited 0 offline. npm.cmd ci --no-audit --no-fund installed 354 packages and regeneration preserved the schema hash. npm flagged the MSW postinstall script as unapproved. No approval was needed for the Node test workflow. Frontend isolation used Vitest 4.1.12, Testing Library 16.3.3 and MSW 2.15.0. Tests cover file and text validation, exact multipart keys, abort and late responses, duplicate prevention, errors, scope mismatches, nulls and bounds, requirements and gaps, citations, consent and stale approval, local and external modes, fallback, rejection, abstention, highlight confirmation, expiry, cache eviction, download and deletion. Node warned about unavailable localStorage. Unit testing spies on writes and the real Edge run checks both storage areas. These mocked tests provide no live provider quality measurement.

## Actual Edge workflow

Used Playwright Core 1.66.0 to drive installed Microsoft Edge against loopback Vite and a real single-worker FastAPI process with a cached model and Groq key removed. No user documents. A synthetic analyst TXT and pasted description produced 6 requirements, 3 evidence records and approximately 35.71% assessable alignment with 100% coverage. Inspected expanded requirements, evidence, gaps, recommendations and a guidance source. Generated local recommendations with zero provider requests. Opened and canceled the real preview, exported JSON and confirmed deletion. Mobile input used separate TXT resume and job files and returned 50% with 2 requirements and 1 evidence record. Both records were deleted. Cold backend analysis took 22.68 seconds on the first run. A repeat took 69.6 ms. These are individual request timings, not load tests.

Saved 45 synthetic PNGs under outputs/phase72/screenshots/. The prefixes new, error, ready, overview, requirements, evidence, source, gaps, recommendations, guidance and preview each have suffixes -375, -768, -1024 and -1440. Loading has a separate loading.png. All four viewport widths passed document overflow checks. Axe 4.14.1 initially flagged chart keyboard focus and heading order. After correction all 11 desktop scans returned zero violations. Enter opened the mobile menu with focus inside. Escape dismissed dialogs. The screenshot set and automated checks cannot establish full accessibility compliance.

## Limitations and Phase 7.3

The API supplies a fixed lifetime and no absolute expiry. There is no accurate countdown. Background tabs can delay expiry detection. Browser navigation can retain opaque IDs. Stopping a wait cannot guarantee cancellation on the server. Health polling and automatic query cleanup are best effort. No secure erasure is promised. Keep the local server private. Review outgoing details manually. No live provider was authorized or exercised. The actual browser used TXT files. Existing backend tests cover the other formats.

Next verify real expiry and stale approval under concurrent updates, provider failures over HTTP with synthetic inputs and authorization, PDF and DOCX browser pairs, keyboard and assistive technology across engines and slow or interrupted connections. Preserve local defaults and phase boundaries.
