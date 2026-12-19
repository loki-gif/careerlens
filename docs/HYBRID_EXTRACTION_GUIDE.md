# Local and hybrid operation

## Phase 8.1.1 validation

Use the [current evaluation procedure](PHASE_08_1_1_LIVE_HYBRID_VALIDATION_REPORT.md) for synthetic comparisons. scripts.live811 requires explicit live enablement and synthetic-job permission. It shares one persistent 32-request maximum across both modes. The smoke reserves at most one attempt. Only exact single-technology proposals with technical or tool categories can enrich a local job. Descriptive multiword terms stay local for review. Processing a job gives no authorization to process resume context.

Start with Local NLP. Curated stays the compatibility default. Dynamic AI and Auto retain their existing external extraction semantics. Hybrid NLP + AI runs local first. An authorized request can still make zero provider calls.

```powershell
python -m src.cli --resume outputs/phase81/fixtures/group.txt --job outputs/phase81/fixtures/short.txt --extraction-mode local --matching-mode hybrid --scoring
python -m src.cli --resume outputs/phase81/fixtures/group.txt --job outputs/phase81/fixtures/devops.txt --extraction-mode hybrid --matching-mode hybrid --scoring --format json
```

The browser harness generates these synthetic files. In Python pass AnalysisConfig(extraction_mode="hybrid", allow_external_job=True) only after deliberate permission. The CLI equivalent is --allow-external-job. API multipart uses allow_external_job=true. This never grants permission for external recommendation context. Legacy CLI dynamic invocation itself selects external processing.

Candidate reconciliation compares a proposed requirement with the original statement and accepted groups. The extractor selects single named unknowns in narrow line forms, skips competing unknowns on the same line and excludes known mentions, examples and complex logic. The provider receives the selected job statements. Resume text, evidence, scores and taxonomy are outside the payload. Review job content before authorizing. Pattern filters cannot guarantee anonymity. Avoid provider use with sensitive data.

A proposal must survive existing structured validation, source and priority checks, agree with the unknown name and single-member relationship, preserve applicable proficiency and fit an allowed category. Conflicts stay visible. Accepted additions are marked llm_enriched. Duplicates are merged with references. No external proposal replaces accepted local logic. Inspect requested_mode, method, fallback, warnings, status, local.enrichment and statement plans. Provider failures can produce partial local results. Empty responses leave review work. Processed lines do not guarantee complete extraction.

Enrichment ceilings include 900 characters and ten units per chunk, three chunks, four requests, one retry, eight seconds wait budget, 45 seconds processing budget, 30 rows, zero correction rounds and 1,024 output tokens. A caller can lower the limits. There is no demonstrated live benefit yet.

## Historical Phase 8.1 optional live verification at 701552f, unexecuted

Only after explicit approval for the corresponding synthetic jobs, inject GROQ_API_KEY securely in the process and enable the live switch. No .env loading is required. These are separate permissions. The second command requires its own authorization and frozen holdout. No resume permission is involved.

```powershell
$env:CAREERLENS_LIVE='1'
python -m scripts.live81 --permission job
python -m scripts.live81 --permission holdout-job
$env:CAREERLENS_LIVE='0'
```

The job pair is short and long DevOps. The holdout pair is the fourth and twelfth jobs, selected for named unknowns before any provider results. The driver caps each job at one request with no retry, spaces jobs by ten seconds, stops on fallback or partial processing and refuses to overwrite an existing run under outputs/phase81/live. If nothing qualifies, record zero requests as local processing. A two-case smoke cannot establish live accuracy.
