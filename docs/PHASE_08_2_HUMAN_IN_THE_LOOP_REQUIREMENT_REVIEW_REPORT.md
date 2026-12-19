# Phase 8.2 | Human review and safe recalculation

## Implementation checklist

- [x] Inspect 1923354, capture historical output checksums and run offline baseline.
- [x] Introduce immutable review records, exact server-selected sources and typed operations.
- [x] Reuse hybrid_match and score_analysis on stored evidence. Atomically replace the analysis with unchanged expiry and invalidate stale advice.
- [x] Regenerate OpenAPI and integrate local React drafts, preview, conflict handling and score comparisons.
- [x] Verify revisions against clean calculations and exercise synthetic browser scenarios.
- [x] Complete regressions, documentation, historical integrity checks and final checkpoint.

Remaining Phase 8.1.1 live Groq evaluation is deferred by user decision. No live drivers were invoked.

## Outcome

Phase 8.2 adds optional human review to the existing local application. Extraction can miss a new term, misinterpret a list or assign the wrong priority. A user can now correct the job scope while holding the evidence and scoring policy fixed. A higher score after removing a requirement says nothing about new candidate competence.

Started on clean master at 192335418bb5835833b6e9b2d6027dbebb053260 with zero remotes. Backend checkpoint ec1decc and UI plus evaluation checkpoint a2a1afc precede the documentation checkpoint. Use `git log -3 --oneline` for final identities. Generated outputs stay ignored. No remote, publish, scoring change or Phase 8.3 work.

## Workflow and architecture

Read the [review guide](REQUIREMENT_REVIEW_GUIDE.md), [five architecture diagrams](RECOMPUTATION_AND_REVISION_ARCHITECTURE.md) and [API contracts](API_CONTRACT.md). Analysis responses and exports include original and current interpretations. Review captures the operation, identity, method, source, optional note and status. An exact listed slice is a verified quotation. Custom claims without a slice remain explicitly unsourced. Neither contributes resume evidence. Existing job consent never authorizes recommendations.

Users can confirm, edit, add, exclude, restore, individually reset, discard, explicitly reset all, interpret unresolved lines, dismiss and reopen. Single, mandatory and alternative groups use existing hybrid semantics. Illustrative parents keep examples out of scoring. User edits retain the original source even if the interpretation changes. Original machine methods remain inspectable. Reviews are bound to an analysis and expected revision. History retains 20 summaries within a 200-apply limit. On conflict refresh and rebuild. Validation and failed recalculation leave the current snapshot intact. Every successful revision invalidates recommendations and preview approval. The matching and scoring modules and historical extraction code are unchanged.

## Verification and acceptance

| Area | Executed result | Status |
|---|---|---|
| Baseline | Clean repository, dependency check, 595 offline passes with 3 skips, 2 cached passes, 39 frontend passes | Passed |
| Functional | API filters, operations, constraints, illustrative parent, exact sources, unknowns, groups, rollback and competing writers. API suite 70 passed, 1 skipped within offline suite | Passed |
| Correctness | Seven corrected scopes. Active inputs, expected decisions, expected alignment and gaps, clean matching, scoring and gap equivalence each 7/7 | Passed |
| Security | Stale approval, stale revision, foreign draft, expired and deleted analysis, injected failure and unsafe input tested. No provider transport, repeated parsing or repeated extraction in seven revisions | Passed in tested cases |
| Regression | pip check clean. 618 offline passes, 0 failures, 3 skips. Two cached MiniLM passes separately with 619 deselected. No historical file changes across 713 SHA-256 comparisons | Passed |
| Frontend | OpenAPI regenerated and compared to app, generated types, TypeScript, ESLint, 47 unit tests with no failures or skips, production build | Passed |
| UI | Eleven requested scenarios in Edge. Four viewport widths, no measured horizontal overflow and zero violations across ten axe scans | Passed in tested flows |
| Live provider | Live synthetic test skipped, remaining authenticated Phase 8.1.1 evaluation intentionally deferred | Deferred |

Offline skips were test_real_api, test_sample_regression and test_live_synthetic. The first two ran with the integration flag. Synthetic negative tests intentionally produce 409 and 503 responses. The first browser pass timed out locating the mobile priority select. A role-based selector resolved it. An initially ambiguous source assertion was scoped to the expanded quotation, and the test input helper now accepts a regex. Final runs passed. Node emitted an experimental localStorage warning. Browser assertions found no local or session storage entries. Git on Windows warned about LF conversion. Whitespace checks passed.

## Frozen recalculation replay

The evaluator uses one synthetic billing resume with applied Python and a short required Python and SQL job containing an unresolved NimbusForge statement. The JSON dataset SHA-256 is `5c22752aab107d212578b92a42b17940fde46ad9fc3f8f87a0d612fdf02f7f7c`. Independently specified groups, outcomes, alignment and gap labels precede each run. The clean path constructs corrected JobRequirements outside proposal processing and runs the existing hybrid matcher and scorer on the original evidence. Full dataclass equality includes candidate similarities and exact alignment values. No floating point tolerance was needed. Clean equivalence measures orchestration consistency, not the accuracy of the shared NLP algorithms.

| Operation from 50% assessable alignment | After | Gap behavior |
|---|---:|---|
| Confirm Python | 50% | SQL remains |
| Exclude SQL | 100% | SQL outside scope |
| Exclude both | Unavailable | No active gap |
| Link NimbusForge to original statement | 33.33% | Two required gaps |
| Add unsourced SlateOrbit | 33.33% | Two required gaps |
| Group Python OR SQL | 100% | Satisfied alternative record |
| Group Python AND SQL | 50% | Partial group and SQL gap |

Every case checked original and current source slices, original requirements and unchanged evidence, locally generated advice invalidation, rejection of an earlier preview, and rollback with an injected matcher pipeline failure. All checks passed for all seven cases. The empty case has no active sources. API negative tests also rejected a fabricated slice and an exact substring outside listed boundaries. No forged references or fabricated resume records were accepted in the exercised cases. A signature scan of 43 text artifacts found zero key, private-key or preview-token patterns. This is a targeted check, not exhaustive secret detection.

## Browser and latency

The controlled runner uses cached MiniLM, disabled network transport for generation and extraction, local stand-ins and synthetic files. Scenarios covered keyboard confirmation on short DevOps, priority correction on long DevOps, Tableau AND Power BI changed to OR with Tableau support, mobile custom addition with an evidence gap, exclusion, restoration, stale local advice, stale external disclosure, conflict and deletion. The mobile workflow was performed at 375 pixels. Scenarios 4 and 11 share a single recorded step. The stale writes and stale authorization checks use HTTP inside the browser harness. Unit tests additionally exercise the conflict UI. There were zero recorded provider invocations. Screenshots cover 1440, 1024, 768 and 375 pixels. Axe checked 1440 and 375.

Elapsed milliseconds on this Windows workstation with three Torch threads. Ranges are observed minima and maxima. Timing includes local TestClient request overhead for HTTP actions.

| Measurement | ms |
|---|---:|
| First analysis in process, cached model on disk | 5770.93 |
| Subsequent initial analyses, six | 25.07–32.32 |
| Validate, seven | 2.75–4.09 |
| Apply including confirmation and empty, seven | 2.69–27.21 |
| Apply with nonempty matching, five | 17.66–27.21 |
| Matcher, five | 14.09–22.77 |
| Score including gaps, five | 0.064–0.114 |
| Gap iteration inside scoring, five | 0.006–0.014 |
| Downstream calculation including matching and scoring, five | 14.21–22.93 |
| Revision response decoded to visible comparison, final seven Edge observations | 18.92–47.96, median 23.31 |

The browser timing stream appends across attempts. Use the last seven revision render samples for this final run. Playwright observation includes scheduling. The first model load includes import and initialization with local weights. No network download was timed. These short workloads do not establish production capacity or broad accuracy.

## Files and evidence

- New backend modules review.py and recalculation.py. Modified contracts.py, main.py, store.py and recommendations.py under backend/app. Tests in tests/api/test_review82.py and test_api.py.
- New frontend/src/Review.tsx. Updated App.tsx, App.test.tsx, Recommendations.tsx, Scope.tsx, Views.tsx, api.ts, validate.ts, schema.ts and style.css there. Browser runner changes in frontend/e2e.mjs and scripts/browser73.py. New scripts/evaluate82.py.
- New report, review guide and architecture document. Updated README, PROJECT_STATUS, API_CONTRACT, FULL_STACK_TESTING_GUIDE, RAG_ARCHITECTURE and docs/openapi.json.
- Ignored outputs/phase82 contains baseline/identity.json and logs, datasets/review.json, revisions and comparisons by case, diagnostics/history.json and privacy.json, performance/revisions.json and nlp.jsonl, reports/revisions.json, python.xml, tests.log, model.log, ui.log, build.log and nlp-browser.json.
- See outputs/phase82/screenshots/{review,editor,comparison,local-recommendations,privacy}-{1440,1024,768,375}.png. The retained failure-msedge.png records the original selector timeout.

## Reproduce

Run in a disposable PowerShell session at the project root with the existing virtual environment, cached MiniLM, frontend dependencies, Edge and free ports 8173 and 5273. The historical comparison requires the original ignored baseline/identity.json and files from this workspace. A fresh checkout cannot independently reconstruct the pre-change checksums. Preserve that manifest. The commands regenerate Phase 8.2 reports.

~~~powershell
$p = '.\.venv\Scripts\python.exe'
$env:CAREERLENS_LIVE = '0'
$env:HF_HUB_OFFLINE = '1'
$env:PYTHONUTF8 = '1'
Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
Remove-Item Env:CAREERLENS_INTEGRATION -ErrorAction SilentlyContinue
git status -sb
git log -3 --oneline
@(git remote).Count
& $p -m pip check
& $p -m pytest -q tests/api --tb=short
& $p -m pytest -q --tb=short --junitxml=outputs/phase82/reports/python.xml
$env:CAREERLENS_INTEGRATION = '1'
& $p -m pytest -q -m integration --tb=short
Remove-Item Env:CAREERLENS_INTEGRATION
& $p -m scripts.evaluate82
& $p -c "from backend.app.main import app; import json,pathlib; pathlib.Path('docs/openapi.json').write_bytes((json.dumps(app.openapi(),sort_keys=True,indent=2)+'\n').encode())"
Push-Location frontend
npm.cmd run generate
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Pop-Location
& $p -m scripts.browser73 --mode nlp --phase82
& $p -c "from scripts.evaluate82 import integrity; print(integrity())"
git diff 1923354 --check
git status -sb
~~~

## Limitations and next step

The app assumes a trusted single-user loopback process. Temporary records and recent summaries disappear on expiry, deletion or restart. No durable undo history, cross-device drafts or nested Boolean editor is provided. Multi-member constraints apply to the group. Manual interpretations and taxonomy choices require judgment. Source verification establishes textual location only. The UI compares the immediately previous scope in the current page. External contexts are rebuilt on demand and need fresh permission. Accessibility checks cannot replace assistive technology testing. Next, evaluate independent reviewers on more diverse jobs, including complex qualifications and ambiguous responsibilities, before considering further automation.
