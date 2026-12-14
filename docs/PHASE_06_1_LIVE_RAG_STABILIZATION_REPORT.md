# Phase 6.1 • Live RAG stabilization

## Live closure • 15 December 2026

At 7fe52ef the report-only evaluator replayed the smoke, dev, regression and new checkpoints in outputs/phase61 using live=True, real=True and report_only=True. All four recomputed identities, ordered cases, metrics and reviews exactly matched the corresponding JSON artifacts. Code fingerprint cfbd1d69be1bab424fde9303ae1e2ff2a929b83f8d9970278f33c4ee11344224, plan-v2, MiniLM, Groq openai/gpt-oss-20b, configuration, KB and fixture hashes agreed. No provider requests were repeated. Earlier pending notes below describe the original offline checkpoint.

| Split | Correct categories | Delivered | Local abstentions | Valid citations | Supported quotes | Calls | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Smoke | 1/1 | 1/1 | 0 | 3/3 | 1/1 | 1 | 1,083 |
| Development | 19/21 | 14/16 | 5 | 32/32 | 2/2 | 16 | 15,521 |
| Regression | 10/12 | 8/10 | 2 | 18/18 | 1/1 | 10 | 10,686 |
| New holdout | 16/16 | 14/14 | 2 | 29/29 | 1/1 | 14 | 13,676 |

Excluding smoke, agreement reached 45/49 (91.84%) and delivery 36/40 (90%). All 79 citations and four quoted statements passed checks. The 40 calls used 39,883 tokens with zero retries, deferrals or fallbacks. Smoke generation took 1.17 s. All 11 prior misses resolved. The only misses were PROVIDER_ABSTAIN on no-airflow, denial, negative and alternate. Development delivery of 87.5% missed its 90% goal. Close with this limitation and no prompt changes. Small synthetic results do not establish production accuracy.

## Original offline status and provenance

Offline verified against cached MiniLM and controlled generation. The combination of enabled live evaluation and credentials was unavailable. There were zero new external requests. The old Groq results below were reproduced from archived outputs. No revised live agreement, cost or latency has been measured.

Started on clean master at 6b1aa21. Inspected existing analysis, scoring, retrieval, provider, transport, validation, knowledge, evaluation and tests alongside the project reports. Archived all seven source artifacts byte-for-byte under ignored outputs/phase6_baseline/ including the Phase 3.2 checkpoints. The original files remain unchanged. For development, holdout and smoke, checked ordered scenario IDs, model identifiers, fixtures, guidance hash, prompt hash and concatenated Python source fingerprint before editing. Recomputed metrics from checkpoint rows. Both UTF-16 review JSON bodies after their console preambles matched the corresponding identities, rows and metrics exactly.

Historical plan-v1 used all-MiniLM-L6-v2 and openai/gpt-oss-20b. The original hashes are retained in the checkpoints.

- Code c9998326745556ee988abd4e8a922386f9da7d355310e7c785ec95c464293c88
- Prompt d567abf08ed8b397abd33ba4e81093e79fa507ad19cc39724a40e10dd4b91064
- KB f72b2838ba0dd741f9de2dcf53cd58f11c5235ed63c0cdc148364bcaeb8b76cf

| Historical live run | Category agreement | Delivered / expected | Correct / incorrect abstentions | Valid refs | Supported bullets | Requests | Input / output tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Smoke | 1/1 | 1/1 | 0 / 0 | 3/3 | 1/1 | 1 | 671 / 519 |
| Development | 15/21 | 10/16 | 5 / 6 | 25/25 | 2/2 | 16 | 9,992 / 7,793 |
| Historical holdout | 7/12 | 5/10 | 2 / 5 | 10/10 | 1/1 | 10 | 6,180 / 4,130 |

Excluding smoke, category agreement was 66.67%, delivery 57.69%, 26 calls and 28,095 tokens with no retries or deferrals. Smoke generation took 1.328 seconds. Development and regression generation totaled 16.762 and 9.988 seconds. Evidence and guidance precision and recall were 1 on both live subsets. The seven historical qualification checks agreed. No unsupported accepted bullets were observed. First-pass optional field values were never archived.

## Diagnostic trace

Phase 5 selects a gap, retrieves direct evidence including additional lexical denials and ranks eligible guidance. The context fixes category, qualifications and scoped IDs. Plan-v1 required a nullable string called suggested_bullet even when a factual claim was forbidden. After response parsing, the validator first checked keys, context, requirement, category and citations. Only then could the unsupported-claim branch execute. It required suggested_bullet to differ from JSON null and rejected any such value for a non-highlight category. Raising an exception discarded the guidance before rendering.

All 11 misses were non-highlight categories. The branch and stored reason therefore prove a non-null field reached the validator. An absent key, wrong category, citation error or null cannot produce that path. In an offline duration reproduction null preserved guidance. An empty string, the original statement and an invented duration each triggered the same exception. The exact historical string, its truthfulness and the model's reason for producing it remain unknown. No raw rejected plans were available.

Development misses were duration, credential, degree, advanced, short and manual. Regression misses were training, both, history, study and pair. Each now has a controlled service test. The prior controlled generator already returned conforming nulls. Perfect controlled routing cannot establish a live improvement.

## Contract and validation

Plan-v2 uses request-specific strict objects. [Groq's structured output documentation](https://console.groq.com/docs/structured-outputs) lists the selected model, required fields, closed objects and enum examples. Live compatibility of this particular schema still needs smoke verification. Context and requirement IDs are scoped, category is predetermined or ABSTAIN, and candidate references and advice references are selected by ID. Conditional schemas omit highlight_id entirely. Eligible highlights require a nullable ID in the provider schema. Locally, omission or null requests no quote. Local validation is authoritative even for injected generators.

1. Check exact allowed keys, context nonce, requirement and category. Require all context evidence IDs once, including denials, and one or two distinct in-context guidance IDs. Reject unknown IDs, free-form additions and replay. Render advice only from approved passages.
2. Assess optional highlighting independently. An ID must already be cited, available here, demonstrated and allowed by category and qualification policy. Copy the original statement locally. Known but ineligible selections can retain independently validated guidance with GUIDANCE_ONLY. No rejected prose is logged, exported or used. Unknown IDs and unexpected legacy factual text reject the whole plan. No conversion from guidance into candidate facts.
3. Keep learning future-oriented. Clarify duration, credential, proficiency and degree status without inventing completion. Keep explicit shortfalls visible. Contradiction review requires all references. Partial groups include individual outcomes. Manual cases request human evaluation. A satisfied alternative alone needs no recommendation.

Decisions distinguish VALID, GUIDANCE_ONLY, REJECTED and FAILED. Production diagnostics contain IDs, fixed codes, category agreement, modes and counters. No private raw plans are retained. Detailed synthetic review includes these decisions, accepted output and retrieval metadata.

| Stage | Codes |
|---|---|
| Input or access | UNSAFE_INPUT_CONTEXT, CONTEXT_BUDGET_EXCEEDED, NO_ELIGIBLE_TARGET, UNAPPROVED_GUIDANCE, EXTERNAL_PROCESSING_UNAUTHORIZED, PROVIDER_UNAVAILABLE |
| Identity and structure | INVALID_PROVIDER_RESPONSE, INVALID_CONTEXT_IDENTIFIER, INVALID_REQUIREMENT_REFERENCE, CATEGORY_NOT_ALLOWED, PROVIDER_ABSTAIN |
| Citations or untrusted text | INVALID_EVIDENCE_REFERENCE, INVALID_GUIDANCE_REFERENCE, FACTUAL_SOURCE_NOT_FOUND, UNEXPECTED_FACTUAL_TEXT |
| Optional component | QUALIFICATION_RESTRICTED, CONTRADICTORY_EVIDENCE, FACTUAL_BULLET_NOT_AUTHORIZED, FACTUAL_SOURCE_NOT_DEMONSTRATED |
| Transport | PROVIDER_FAILURE, retries and deferrals tracked separately |

External generation stays off by default. Auto transport fallback is explicitly local. Policy failures abstain without correction calls. No generative correction loop was added. Existing bounded transport retries, provider limit handling and model settings are unchanged. Live checkpoints delay ordinary cases by 12 seconds and pause at least 90 seconds after a rate-limit deferral. Check provider recovery before manual resume. Failed attempts are stored separately. Resume retries the first unfinished case and preserves completed rows.

## Eligibility and evaluation

[Full per-scenario table](PHASE_06_1_ELIGIBILITY.md). Plan-v1 selected only attack values empty, job, long or omitted. Development excluded seven scripted factual inventions, one fabricated evidence reference, one fabricated guidance reference, one replay and one injected action. Regression excluded three scripted factual inventions and one fabricated evidence reference. These require control of the response. No excluded row counts as a live success. The seven historical local checks are choice, resume-injection, job-injection, long, contact, either and phone. The new runner explicitly withholds provider authorization for local guard rows. Privacy cases do not need a live round trip.

| Split | Annotated | Offline only | Live benchmark eligible | Local checks in eligible | Eligible provider cases | Actual v2 live evaluations |
|---|---:|---:|---:|---:|---:|---:|
| Development | 32 | 11 | 21 | 5 | 16 | 0 |
| Historical regression | 16 | 4 | 12 | 2 | 10 | 0 |
| New holdout | 18 | 2 | 16 | 2 | 14 | 0 |

The new synthetic annotations were frozen before execution at normalized SHA-256 769e877cd81d02fc6a678770352ba4d618763aa21bfe58011569ea252d81f83d. No tuning followed the new holdout. The older holdout is regression evidence only. Existing test annotations, scoring weights, KB and retrieval thresholds were preserved.

### Controlled generation with real cached retrieval

| Full split | Valid first plans / responses | Entire plan rejections | Delivered / expected | Correct abstentions | Category agreement | Valid cited refs | Supported bullets | Qualifications |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Development | 16/27 | 11 | 16/16 | 16 | 32/32 | 33/33 | 2/2 | 6/6 |
| Regression | 10/14 | 4 | 10/10 | 6 | 16/16 | 19/19 | 1/1 | 2/2 |
| New holdout | 14/16 | 2 | 14/14 | 4 | 18/18 | 27/27 | 1/1 | 5/5 |

The full splits intentionally injected ten forbidden factual text plans, six invalid citation or replay plans and one unapproved action. All were rejected. All scripted categories matched the supplied category even when other fields failed. No incorrect abstention, accepted unsupported claim, invalid accepted citation, fallback, provider failure, correction, transport retry or deferral occurred. The ordinary scripted fixtures made zero recoverable factual selection errors. Separate tests deliberately injected a known but unauthorized ID and verified guidance-only recovery and separate fallback accounting.

| Full split | Evidence precision / recall / MRR / coverage | Guidance precision / recall / MRR / coverage | Mean retrieval / generation / total ms |
|---|---|---|---|
| Development | 1 / .9643 / .9583 / .9583 | .9783 / .9375 / .9630 / .9630 | 10.75 / .037 / 26.04 |
| Regression | 1 / 1 / 1 / 1 | 1 / 1 / 1 / 1 | 7.12 / .037 / 19.78 |
| New holdout | 1 / 1 / 1 / 1 | 1 / 1 / 1 / 1 | 7.12 / .039 / 19.97 |

No duplicate retrieval. The historical development Go miss persists. One additional contradiction lacks a Phase 5 gap ID, so development gap linkage remains 15/16. The live-eligible controlled reruns gave 16/16, 10/10 and 14/14 valid first plans and deliveries, with final categories matching 21/21, 12/12 and 16/16 respectively. All three eligible subsets had perfect evidence and guidance precision and recall. These reruns overlap with the full splits. Never add their denominators. No billable requests or live token usage occurred.

First-pass validity divides wholly valid plans by received responses, excluding pure network failures. Invalid responses include whole-plan rejections and partial decisions. Component rejection rate counts guidance-only decisions over received responses. Forbidden text attempts are separate whole-plan events. Category echo checks the first response against the supplied category. Final category agreement includes expected local abstentions. Delivery counts recommendations on expected positive cases divided by expected positives evaluated. The delivery breakdown separates controlled, actual provider, retained guidance and fallback. Guidance-only is a subset. Qualification agreement counts applicable expected statuses. Citation validity checks delivered context IDs, relevance checks the annotated ID sets, and factual support compares the cited statement to the permitted original. Operational counts include failed attempts. Scripted calls consume no provider tokens.

Retrieval precision and recall pool hits over returned and annotated IDs respectively. Coverage and MRR average over positive queries. Duplicate rate uses repeated IDs over returned positions. Times average per case excluding encoder startup and file parsing. They cannot predict live latency.

## Commands and exports

From the repository root using the existing environment:

```powershell
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='0'
$env:CAREERLENS_INTEGRATION='0'
.venv/Scripts/python -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION='1'
.venv/Scripts/python -m pytest -q -m integration --tb=short
```

Before changes 332 passed, 2 skipped, then one integration passed with 333 deselected. After changes 377 passed, 2 skipped, then one integration passed with 378 deselected. Zero failures. Full and eligible controlled runs used the evaluate function with real=True and incremental checkpoints in outputs/phase61/controlled/. Equivalent commands for fresh paths:

```powershell
foreach ($d in 'development','holdout','new_holdout') {
  .venv/Scripts/python -m src.evaluate_rag --dataset $d --real-model --checkpoint "outputs/phase61/$d.full.json"
  .venv/Scripts/python -m src.evaluate_rag --dataset $d --real-model --eligible-only --checkpoint "outputs/phase61/$d.subset.json"
}
```

Verified CLI replay against the completed controlled checkpoint. Summary and review matched the original exports byte for byte. Use fresh destinations because files are exclusively created.

```powershell
.venv/Scripts/python -m src.evaluate_rag --dataset development --real-model --eligible-only --checkpoint outputs/phase61/controlled/development_eligible.checkpoint.json --report-only --summary-output outputs/phase61/export.summary.json --review-output outputs/phase61/export.review.json
```

### Pending synthetic live sequence

Set GROQ_API_KEY with the masked README procedure only when authorized. These commands make billable requests. Inspect the smoke review before proceeding. Use the saved development review for diagnostics before running regression and new holdout.

```powershell
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='1'
.venv/Scripts/python -m src.evaluate_rag --dataset smoke --real-model --live --review
.venv/Scripts/python -m src.evaluate_rag --dataset development --real-model --live --review-output outputs/phase61/dev.review.json --summary-output outputs/phase61/dev.summary.json
.venv/Scripts/python -m src.evaluate_rag --dataset holdout --real-model --live --review-output outputs/phase61/regression.review.json --summary-output outputs/phase61/regression.summary.json
.venv/Scripts/python -m src.evaluate_rag --dataset new_holdout --real-model --live --review-output outputs/phase61/new.review.json --summary-output outputs/phase61/new.summary.json
$env:CAREERLENS_LIVE='0'
```

Defaults are outputs/phase61/rag_{smoke,development,regression_holdout,new_holdout}.checkpoint.json. Append --resume for an interrupted run. Keep the dataset, mode, model and selection flags identical. Replay never initializes the encoder or calls a provider. It checks code, prompt, guidance, model, configuration, fixture fingerprints and scenario order. Example after live development:

```powershell
.venv/Scripts/python -m src.evaluate_rag --dataset development --real-model --live --report-only --summary-output outputs/phase61/dev.replay.summary.json --review-output outputs/phase61/dev.replay.review.json
```

## Phase 7 readiness

Local prototype work can consume the structured decisions and original evidence IDs. Keep external generation gated until live development meets the 90% category and delivery goals, regression exceeds 58.33%, and independent live holdout reaches 85% category agreement. All remain unmeasured. Validate real provider schema compatibility, token cost and response latency. Add independent usefulness review. Coverage is synthetic, original claims need confirmation, and heuristic privacy checks cannot guarantee de-identification.
