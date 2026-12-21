# CareerLens status

## Phase 11.2 | Local Compose deployment

The [two-service deployment](DOCKER_DEPLOYMENT_GUIDE.md) runs on Docker Desktop Linux amd64 at http://127.0.0.1:8080. The single backend worker initializes verified offline MiniLM weights. No provider credentials, application volumes or public backend port. Native Python and Vite workflows remain available.

[Verification report](PHASE_11_2_DOCKER_CONTAINERIZATION_REPORT.md) covers 734 offline backend passes, two cached integrations, 56 frontend passes, 21 browser scenarios and 12 PDF reports on each platform. Preserved 1,629 historical outputs. Image CVE scanning is incomplete because Docker Scout required authentication. Public deployment remains blocked. No publishing or CI work has begun.

## Phase 11.1 | Verified locally

The [security and reliability checkpoint](PHASE_11_1_SECURITY_AND_RELIABILITY_REPORT.md) adds bounded upload processing, body deadlines, shutdown cleanup, stricter export and external-context checks and separate regression outputs. Final offline results include 734 Python passes, three skips, two cached integrations run separately, 56 UI passes, 21 Edge scenarios, 20 clean automated axe scans, 12 synthetic PDFs and 1,398 unchanged historical files. No live provider calls. No persistent storage work.

[Security model](SECURITY_AND_PRIVACY.md) · [Operational limits and public deployment blockers](DEPLOYMENT_READINESS.md). Next decision is whether to authorize isolated local container planning. No Phase 11.2 work has started.

## Phase 10 | Verified locally

[Interface and reports](PHASE_10_UI_UX_AND_REPORT_EXPORT_REPORT.md) adds review and evidence filters, scope guidance, weekly capacity and two revision-checked PDF downloads. Verified 713 offline Python tests with three skips, two cached integrations, 56 UI tests, 15 Edge scenarios, 20 clean current axe scans, 12 synthetic PDFs and 1,206 unchanged historical files. No live provider evaluation. Keep deployment, storage and accounts out of this checkpoint. Remaining checks include physical mobile devices, assistive technologies and broader font coverage.

## Phase 9 | Verified locally

The [personalized learning roadmap](PHASE_09_PERSONALIZED_LEARNING_ROADMAP_REPORT.md) is available by explicit request. Its 34 local exercises and three project templates use career-roadmap/v1. Scoring, resume claims and recommendation consent remain separate. [User guide](ROADMAP_USER_GUIDE.md) · [Architecture and diagrams](LEARNING_ROADMAP_ARCHITECTURE.md) · [Catalog maintenance](LEARNING_KNOWLEDGE_BASE_GUIDE.md).

Final results include 701 offline Python passes with three skips, two cached MiniLM passes, 52 frontend passes, 12 Edge scenarios, six clean axe scans, ten synthetic plans, seven revision comparisons and 1,080 unchanged historical files. Run python -m scripts.verify9 to check the saved outputs without generating plans.

**Limitations and pending work.** Plans are temporary and expire with the analysis. Export before revision or expiry. Skill coverage, workload estimates and learning outcomes need independent review. No long-term progress account, external course lookup or educational effectiveness claim. Live Groq remains deferred. Phase 10 has not started.

## Phase 8.3.1 | Local evidence corrections

[Verification and limitations](PHASE_08_3_1_EVIDENCE_AND_PARSING_RELIABILITY_REPORT.md). 674 offline passes, three skips, two cached integrations, 47 UI tests, 13 Edge scenarios, seven recalculations and 945 unchanged historical outputs. The two-page fictional replay retained 12 groups and 13.6364% conditional alignment. The targeted holdout shares the development author's assumptions. Independent layouts, real typesetter output and additional competency paraphrases remain unverified. Groq stays deferred. Phase 9 has not started.

## Phase 8.3 | Verified locally

Current checkpoint series includes 654 offline passes with three skips, two cached MiniLM integration passes, 47 frontend passes, seven exact revision comparisons and 791 unchanged historical files. Canonical holdout F1 reached 100% on a small 16-job, single-author synthetic split. Independent external accuracy and broad layout robustness remain unverified. Next evaluate independent annotations and harder ranked retrieval pools. Phase 9 has not started.

Baseline d791237, 618 offline passes, three skips, two cached integration passes, 47 frontend passes. Controlled Edge completed 12 scenarios. Local extraction, conservative related retrieval and seven revision replays verified. Five document fixtures reconstructed 45/45 expected claims. Frozen 24 development and 16 holdout jobs. See [checklist](PHASE_08_3_REAL_WORLD_GENERALIZATION_REPORT.md). Live Groq remains deferred.

## Phase 8.2 | Verified locally, 19 December 2026

Review API, atomic recalculation and revision-bound previews verified with 70 API tests and one skip. React review passed 47 unit tests and all eleven controlled Edge scenarios. Seven synthetic revisions exactly matched clean recalculation. Full regressions passed with 618 offline Python tests, three skips, two separate cached integrations and 713 unchanged historical files. Keep Local NLP recommended. Next work should evaluate review usability with independent tasks. No later phase started. See the [checklist](PHASE_08_2_HUMAN_IN_THE_LOOP_REQUIREMENT_REVIEW_REPORT.md). Remaining Phase 8.1.1 live Groq evaluation is deferred by decision, including the continuation below.

## Phase 8.1.1 | 18 December 2026

**Verified.** 590 offline Python passes, three skips, two cached MiniLM passes, 39 frontend passes and five controlled Edge scenarios. Education and direct duties now retain more specific text. Local groups keep their IDs through enrichment. The short DevOps regression matched 8/8 and the long matched 27/28. No scoring policy changes.

**Live recovery.** The user completed the hybrid smoke and attempted wider evaluation. Hybrid recovered one correct group and retained all 42 local groups across four jobs. HTTP 400 schema errors left one hybrid job partial and the dynamic smoke failed. No shared three-way completed comparison exists. The recovery suite passed 595 offline Python tests with three skips. The separate continuation inherits 3/32 used and is deferred. Historical instructions remain in [the recovery procedure](PHASE_08_1_1_LIVE_HYBRID_VALIDATION_REPORT.md#current-continuation-commands). Keep Local NLP recommended.

**Risks and next work.** The new synthetic holdout has only six jobs. Descriptive technology names, category disagreement, lexical alias flags and incomplete scope require review. Phase 8.2 has not started.

## Phase 8.1 | 18 December 2026

**Completed.** Packaged and verified taxonomy 1.0.0, deterministic local groups and review decisions, optional constrained enrichment, API, React, frozen evaluation and browser flows. [Measurement record](PHASE_08_1_LOCAL_HYBRID_EXTRACTION_REPORT.md).

**Verified.** 554 offline Python passes, three skipped, two cached integrations and 39 frontend passes. Five synthetic Edge scenarios. Holdout 105/116 groups recovered with 107 predictions and all spans valid. DevOps 25/28 canonical hits.

**Risks.** Category and task wording errors, narrow education support, incomplete vocabulary and small synthetic samples. Review decisions do not contribute to alignment. Never infer suitability from incomplete coverage.

**Pending.** Live enrichment value has no measurement. Keep separate job and resume permissions. Use [opt-in steps](HYBRID_EXTRACTION_GUIDE.md) only if authorized. Phase 8.2 read-only-to-editable transition and safe recomputation remain future work. Preserve frozen fixtures and use new data for independent tuning checks.

## Phase 7.4 | Closed, implemented and live evaluated

[Results, methods and commands](PHASE_07_4_EXTRACTION_SEMANTIC_RELIABILITY_REPORT.md)

**Implemented** — Correct coordinate handling, separate span and support checks, one-to-one exact and canonical evaluation, source-aware merging, conservative binary repairs, bounded corrective batches and independently tracked live workflows.

**Verified** — 471 offline Python tests, two cached integrations and 37 frontend tests. Controlled Edge recovery, three local browsers, 38 regression descriptions and 12 new synthetic descriptions. The user ran live job-v4 extraction and RAG. Offline replay confirmed 8/8 short groups, partial long extraction (12 strict and 13 canonical matches of 28 expected) and two validated recommendations with one exact eligible highlight.

**Unresolved** — Canonical recall stayed at 46.43% and F1 declined to 50.98%. Compound logic, missing illustrative parent categories and inconsistent wording remain open. Independent live holdout and scaling evaluations are pending. The 12-role scripted evaluation measures preservation only.

**Proposed Phase 8.1** — Expand local extraction with a versioned occupational taxonomy, technology aliases, deterministic phrase matching and source-aware parsing of relationships and illustrative lists. Reconcile candidates with optional LLM enrichment. Defer editable review to a subsequent subphase. No Phase 8 implementation has started. Earlier entries are historical.

## Phase 7.3 | Local verification

**Completed** — Bounded extraction, explicit incomplete results, evidence attribution fixes, contract checks, recovery UI and synthetic browser automation.

**Verified** — 443 offline Python tests, 2 cached integrations, 37 frontend tests, local Edge/Chrome/Firefox and controlled Edge. See [results](PHASE_07_3_FULL_STACK_VERIFICATION_REPORT.md) and [commands](FULL_STACK_TESTING_GUIDE.md).

**Pending and risks** — Unknown original failure cause, authorized live extraction and RAG, independent quality validation, manual accessibility review. Heuristic filtering and in-memory private use remain constraints.

**Next** — Phase 8 evaluation and user review planning. Preserve the separate permission gates. Earlier phase plans below are historical.

## Phase 7.2 verified locally

[Frontend setup](../frontend/README.md) | [Implementation report](PHASE_07_2_FRONTEND_IMPLEMENTATION_REPORT.md) | [Architecture](FRONTEND_ARCHITECTURE.md) | [Design system](DESIGN_SYSTEM.md)

Completed the React workspace, generated contract, report views, citation dialogs, separate external permissions, export and deletion. Strict TypeScript, ESLint, production build and 31 frontend tests passed. Python verification passed 412 offline and two separate cached integrations. Real Edge and FastAPI smoke tests used synthetic TXT inputs, local MiniLM, rule-based advice and a local preview. No external recommendation was submitted.

Phase 7.3 should verify expiry during requests, concurrent and interrupted flows, browser PDF and DOCX pairs, keyboard and screen reader behavior across browsers, and provider behavior over HTTP with explicit authorization and synthetic inputs. Keep the provider disabled for ordinary tests. Temporary storage, browser history IDs, heuristic redaction and absence of authentication remain local-use limitations.

## Phase 7.1 verified locally

[Backend report](PHASE_07_1_BACKEND_IMPLEMENTATION_REPORT.md) | [API contract](API_CONTRACT.md) | [Architecture](BACKEND_ARCHITECTURE.md)

Completed the Phase 6.1 [live checkpoint review](PHASE_06_1_LIVE_RAG_STABILIZATION_REPORT.md) at fde9105. Delivery reached 36/40 overall and 14/16 on development. Preserve the four original outputs/phase61 artifact sets. Development remains below target.

The local single-worker API passed the synthetic Uvicorn workflow including export and deletion. 412 offline tests passed with 3 skips and both cached integrations passed separately. Controlled benchmarks matched baseline. No new external requests validated the HTTP provider path. Keep external processing opt-in. Risks include cold start, untrusted parsers, temporary memory limits, local access without authentication and imperfect redaction.

The Phase 7.2 client uses docs/openapi.json. Preserve the snapshot and regenerate the TypeScript types after any reviewed API change.

## Phase 6.1 offline verification (historical)

[Stabilization report](PHASE_06_1_LIVE_RAG_STABILIZATION_REPORT.md) and [eligibility matrix](PHASE_06_1_ELIGIBILITY.md). Archived plan-v1 live results delivered 15/26 expected recommendations across 33 cases. All 11 excess abstentions required a non-null factual field where highlighting was disallowed. The original values are unknown. Plan-v2 removes free-text generation and separates guidance validation from optional evidence selection.

377 offline tests and the separate MiniLM regression passed. Cached retrieval plus controlled generation delivered 16/16 development, 10/10 historical regression and 14/14 new holdout recommendations, with all expected abstentions preserved. No external calls in this verification. Report-only export was byte-identical. Live plan-v2 accuracy, cost and latency are pending. Run smoke before the live benchmarks and keep Stage 7 external generation gated. Preserve outputs/phase6_baseline and original checkpoint files.

## Phase 6 offline verified (historical)

Optional recommendations support local rule-based guidance, provider-generated structured plans and labeled auto fallback. External generation requires separate authorization. See [architecture](RAG_ARCHITECTURE.md) and [verification report](PHASE_06_RAG_IMPLEMENTATION_REPORT.md).

### Verified

332 offline tests passed with two opt-in skips. Cached MiniLM guidance recall was 45/48 on development and 24/24 on holdout. Scripted plans exercised rejection and confirmation logic. No unsafe scripted acceptance was observed. Coverage checks flag the curated Kubernetes omission without changing alignment.

### Pending and risks

Live Groq recommendation verification and independent usefulness review are pending. Contact filtering and extraction coverage are heuristic. Confirm all claims manually. Keep consent per request and show source text, warnings and abstention alongside recommendations in Phase 7. No UI or API has been implemented.

## Phase 5 completed (historical)

Optional local hybrid scoring, qualification-aware bounds, weighted assessment coverage, evidence references and prioritized review items are available via `--matching-mode hybrid --scoring`. Semantic remains the default. See the [implementation report](PHASE_05_SCORING_AND_GAP_ANALYSIS_REPORT.md) and [dataset plan](DATASET_EVALUATION_PLAN.md).

### Verified in Phase 5

269 offline passes and two opt-in skips. The separate cached MiniLM regression passed. Phase 4 metrics reproduced. On 32 development and 15 holdout synthetic assessments all arithmetic agreed within 1e-12 and gap F1 was 1 on both. Real MiniLM on 13 synthetic document pairs in three formats gave 36/39 full agreements. Both duration cases used simulated job extraction.

### Pending work and risks

The curated cloud case omits Kubernetes in all formats. Verify extraction scope before using alignment. Policy weights are heuristic. Top-K can hide conflicts. Obtain independent labels, expand layout and omission tests, and validate safe abstention before Phase 6 grounded guidance. No generation, ranking or training is implemented.

## Phase 4 completed (historical)

Local hybrid retrieval is optional. Semantic remains the default. Hybrid evaluates individual members, exact terms and aliases, evidence claims, explicit qualifications and logical groups. No overall score. See the [Phase 4 report](PHASE_04_HYBRID_MATCHING_REPORT.md) and [README](../README.md).

## Verified

205 offline tests passed with two opt-in skips. The separate cached MiniLM regression passed. Hybrid recall@3 was 96.97% on 32 synthetic development cases and 100% on 14 holdout cases. Quality accuracy was 33/34 and 15/16 on retrieved pairs. All group outcomes matched labels. The 0.45 hybrid cutoff was selected on development only.

## Risks and next work

These small structured fixtures do not evaluate full resume parsing or establish production accuracy. Duty paraphrases, mixed clauses, qualifications and extraction omissions need review. Phase 5 added synthetic file tests. Independent document review remains pending. Keep uncertain cases reviewable.

## Phase 3 closed

Replayed both live synthetic checkpoints against f801468 and verified all identity fields locally. Groq extracted 43/44 correct groups on development and 13/15 on holdout, with combined micro F1 95.73%. No rate limits across 20 jobs. See the [Phase 3.2 report](PHASE_03_2_PROVIDER_RESILIENCE_REPORT.md) for original fingerprints. SQL capabilities, Swift AND Kotlin, Advanced DAX, unfamiliar categories and wrapped statements remain limitations. These small synthetic datasets do not establish generalization.

Baseline 139 offline tests and the cached MiniLM regression passed. Preserve semantic defaults and keep resume matching local.
