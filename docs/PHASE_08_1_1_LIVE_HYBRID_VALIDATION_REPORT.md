# Phase 8.1.1 | Live hybrid validation and extraction reliability

18–19 December 2026 · master · starting revision 701552f

## Live recovery after bcb8c68

The user ran the original synthetic evaluation in a credentialed PowerShell session. The tables below this update describe the earlier offline phase. **Local NLP remains recommended.** The new results cover four development jobs, no holdout jobs and just one successful external response. Only two of the four hybrid jobs sent a request.

| Case selection | Local F1 | Hybrid F1 | Dynamic F1 |
|---|---:|---:|---:|
| All four hybrid attempts, including the partial job, 45 expected groups | 94.25% | 95.45% | Unavailable |
| Three completed hybrid jobs, 40 expected groups | 96.20% | 97.50% | Unavailable |
| Data analyst, the sole shared attempt across all modes, four expected groups | 85.71% | 100% | 0% after execution failure |
| Completed in all three modes | — | — | — |

The complete three-way intersection is empty. A failed dynamic request contributes four false negatives on the shared attempt. Its precision is undefined because it returned zero predictions. The completed hybrid subset includes the two DevOps jobs processed entirely locally. The partial data engineer job kept its three correct local groups out of five expected. No partial or failed case was counted as completed.

Across all four attempts, local returned 41 correct groups out of 42 predictions and hybrid returned 42 out of 43. Precision went from 97.62% to 97.67%, recall from 91.11% to 93.33%, F1 increased by 1.20 percentage points. The accepted MosaicLens proposal added one true positive, no false positives and removed one false negative. All 42 local records survived. The two errors yielded no proposals. This small result cannot establish a general benefit.

### Diagnosis

* hybrid/02 got HTTP 200 and finish stop in 1,680 ms. Usage was 862 prompt and 1,018 completion tokens. Being near the 1,024 limit does not show that the failed calls were truncated.
* hybrid/03 submitted lines 5 and 7 (PostGIS and StreamQuarry). HTTP 400 after 1,645 ms produced PROVIDER_SCHEMA_REJECTED and PARTIAL_EXTRACTION. Local groups survived fallback.
* dynamic/02 submitted lines 1–7. HTTP 400 after 1,647 ms produced the same code and FAILED. Neither failed response recorded token usage or a finish reason. Total **reported** usage was 1,880 tokens. No recorded 429, timeout, authentication failure, local row rejection or length finish explains these failures.
* The original HTTP handler mapped both json_validate_failed and invalid_json_schema to one exception. The saved data cannot distinguish those subtypes or establish the underlying cause. New diagnostics preserve only these allowlisted codes in schema_error. The schema, prompts, token ceilings and grounding checks remain unchanged.
* The budget was a ceiling. The original loop broke on a newly partial case and always broke on a failed case at smoke index 2, including when read from disk. The latter prevented normal dynamic resumption. A second hybrid invocation alone could have skipped its saved partial case. The parent ledger shows three reservations and no pending transport.

### Current continuation commands

Use scripts.recover811 for this run. The previous live811 commands below are historical. The new driver verifies the frozen dataset, original ledger and reviewed code changes, then binds all original JSON hashes and its own hash to a separate ledger. It inherits three used reservations and the previous request time. Never run the old writer in parallel or reuse the remaining allowance in a second directory. No credential was available in Codex's process or Windows user or machine scopes. Enter the credential only in the masked prompt of the local session.

```powershell
Set-Location 'C:\Users\redba\OneDrive\Desktop\CareerLens'
.\.venv\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE='1'
python -m scripts.recover811
function Invoke-CareerLensRecovery {
    param([ValidateSet('hybrid','dynamic')][string]$Mode,
          [ValidateRange(4,32)][int]$Budget, [switch]$Probe)
    $secret = Read-Host 'Groq API key' -AsSecureString
    try {
        $env:GROQ_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
        $env:GROQ_MODEL='openai/gpt-oss-20b'
        $env:CAREERLENS_LIVE='1'
        $options = @('--permission','synthetic-jobs','--mode',$Mode,'--budget',"$Budget")
        if ($Probe) { $options += '--retry-only' }
        python -m scripts.recover811 @options
        if ($LASTEXITCODE) { throw 'Check recovery diagnostics before continuing' }
    } finally {
        Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
        $env:CAREERLENS_LIVE='0'
        $secret.Dispose()
    }
}
Invoke-CareerLensRecovery -Mode hybrid -Budget 4 -Probe
```

Inspect outputs/phase811/continuation811/hybrid/03.json before the other probe. Check extraction.diagnostics and status after each command. A returned process exit code alone does not indicate complete extraction.

```powershell
Invoke-CareerLensRecovery -Mode dynamic -Budget 5 -Probe
# Review dynamic/02.json before widening.
Invoke-CareerLensRecovery -Mode hybrid -Budget 16
# Review the hybrid results before allocating the remaining quota.
Invoke-CareerLensRecovery -Mode dynamic -Budget 32
python -m scripts.recover811
```

The probes retry only the two previously unsuccessful requests once each. Subsequent passes skip every saved result, including an unsuccessful retry. A new partial or failed case pauses the loop. After reviewing an isolated failure, rerun that mode's wider command to advance. Stop for configuration, quota or persistent errors. An invalid_json_schema response or lost local records blocks widening. An unresolved reservation requires manual inspection. Caps are cumulative across modes. The long dynamic job is scheduled last. The remaining 29 reservations may not cover every chunk.

The original outputs/phase811/live directory remains unchanged. The new continuation811/comparison.json separates original and latest results, paired completion and failure-aware intersections, per-case statuses and split-specific three-way metrics. Original failures remain visible even if a probe succeeds. Running the driver without arguments only refreshes the offline comparison. The continuation has been verified offline and with controlled transport. Authenticated continuation is pending.

## Original offline decision

Prefer **Local NLP** for routine use. Curated remains the backward-compatible default. Local group quality improved in both synthetic splits. Hybrid without permission produced identical groups. Real Groq enrichment remains **pending credentials**. The authorized smoke stopped before transport. The expected model is openai/gpt-oss-20b, whose account availability could not be verified. No measured provider uplift, rejection rate, latency or cost is available. No live requests, tokens, retries, timeouts or rate-limit events occurred. These zeros describe non-execution.

## Baseline and design

The starting branch was clean with zero remotes. No AGENTS.md was present. Baseline verification reproduced 554 offline passes with three skips, two cached MiniLM passes and 39 frontend passes. The prior browser record covered five scenarios. The Phase 8.1 reference scores were 80.26% canonical F1 on development, 94.17% on the synthetic holdout and 89.29% on long DevOps. SHA-256 checks verified 508 prior output files remained unchanged. No scoring weights, model defaults or historical fixtures changed.

The new development suite combines two earlier synthetic DevOps cases and 13 authored technical roles. The six additional jobs were separately annotated and withheld from rule development. All 21 descriptions use synthetic content. Case text, annotations, source positions and evaluator hashes were frozen before baseline measurement. Baseline holdout predictions were saved without inspecting their outcomes until the changes were complete. No subsequent extractor tuning used these labels. One author, familiar phrasing, a small sample and invented tool names constrain generalization.

- Dataset and rules SHA-256 — 2d942011eb517fda82020399d44f0a1aabd7b20b6859adb8298ae8823014e0bc
- job-v4 base prompt JSON digest — fdf74efdb1ef74fc32f8b1f6fbcf7d89a45519812dcce108a6cd901acb86df98. The provider code hash covers the enrichment v1 suffix. Traced requests also hash the actual prompt.
- Taxonomy 1.0.0 SHA-256 — 2f752a20622085e5d0916343fe91bdb278060a17b16867d741d6a71919726b3a
- Baseline and current identity files include model identifier and per-module hashes. Model weights were not downloaded or fingerprinted.

### What changed

The local pipeline preserves original offsets through segmentation, taxonomy recognition, intent filtering, priority selection and relationship parsing. Explicit degree alternatives retain whole academic fields, related disciplines and equivalent practical experience. Unsupported academic mixtures are deferred. Direct duties preserve verb and object, including technology modifiers. Coordinated duty members keep existing logic and the source task remains available. Use statements and illustrative lists retain skill categories more often. New context filters address ordinary uses of support and company-stack descriptions.

Multiword unresolved phrases can be reviewed locally. Enrichment limits external inputs to eligible single names, excludes suspicious or excessive tokens, validates single-member technical or tool proposals and rejects invented duration or level claims. Existing local groups are ordered before accepted additions to preserve IDs. Duplicate proposals are counted. The API exposes reconciliation_ms for the proposal decision loop. It excludes final deduplication and the provider processing timer includes validation and scheduling.

The 383 concepts, 62 aliases and 16 domains remain unchanged. The pinned O*NET CSV contains six Apache Airflow rows and one product called 3DGrid HIPAA Checkup. It provides no standalone PostGIS, HIPAA or ROS example under those spellings. A product name is insufficient evidence of a regulatory requirement. These terms remain gaps. Airflow and Google Cloud Platform are already reviewed aliases. The original [attribution](../data/taxonomy/LICENSES.md) and [rebuild procedure](SKILL_TAXONOMY_GUIDE.md) still apply. The two-build byte comparison passed.

## Measured comparison

Strict and canonical scores agreed on the local and unauthorized hybrid runs. Figures below are pooled percentages.

| Split and mode | Correct / predicted / gold | Precision | Recall | F1 | Median ms |
|---|---|---:|---:|---:|---:|
| Development curated | 9 / 12 / 89 | 75.00 | 10.11 | 17.82 | 0.22 |
| Development original local | 66 / 77 / 89 | 85.71 | 74.16 | 79.52 | 0.77 |
| Development current local | 76 / 78 / 89 | 97.44 | 85.39 | 91.02 | 0.88 |
| Development hybrid without permission | 76 / 78 / 89 | 97.44 | 85.39 | 91.02 | 0.65 |
| Holdout curated | 3 / 4 / 28 | 75.00 | 10.71 | 18.75 | 0.25 |
| Holdout original local | 17 / 23 / 28 | 73.91 | 60.71 | 66.67 | 0.86 |
| Holdout current local | 22 / 23 / 28 | 95.65 | 78.57 | 86.27 | 0.94 |
| Holdout hybrid without permission | 22 / 23 / 28 | 95.65 | 78.57 | 86.27 | 0.77 |
| Live dynamic and authorized hybrid | Pending | — | — | — | — |

Local hardening changed development TP/FP/FN by +10/−9/−10 and holdout by +5/−5/−5. Recall rose 11.24 and 17.86 percentage points. F1 rose 11.50 and 19.61 points. These are gains from local rules. Hybrid without permission changed TP/FP/FN, precision, recall and F1 by zero, retained all 101 local groups and sent nothing. Real incremental TP/FP/FN, preservation, acceptance, unsupported rejections, recall and F1 deltas are unmeasured.

| Current metric | Development | Holdout |
|---|---:|---:|
| Priority | 78/89 | 23/28 |
| Category | 69/89 | 22/28 |
| Relationship | 78/89 | 23/28 |
| Required groups with correct priority | 54/62 | 12/14 |
| ALL_OF | 10/10 | 3/3 |
| ANY_OF | 13/13 | 5/5 |
| Illustrative list | 5/5 | 1/1 |
| Education | 4/4 | 2/2 |
| Experience category and group | 4/4 | 1/1 |
| Duration | 4/4 | 1/1 |
| Proficiency | 2/2 | 1/1 |
| Certification | 2/2 | 1/1 |
| Responsibility | 11/12 | 5/5 |
| Valid spans | 78/78 | 23/23 |
| Legacy lexical flags | 3/78 | 1/23 |
| Named unknown recovery | 0/6 | 0/4 |
| Incorrect abstention proxy | 11/89 | 5/28 |
| Duplicate outputs | 0/78 | 0/23 |
| Failed jobs | 0/15 | 0/6 |

Development education rose from 0/4 and duty accuracy from 5/12. Category agreement improved from 58/89. Holdout category agreement stayed at 22/28. Synthetic unknowns still cost recall.

### Measurement rules

scripts.metrics74 pairs exact sorted lowercase members and relationship one-to-one before applying its canonical alias policy. Same-source links are diagnostic only. Precision divides hits by returned groups and recall by all expected groups. F1 equals twice hits divided by predicted plus expected. Missing groups remain in recall. Category, relationship, priority, duration and level use historical attribute comparisons including same-source links over applicable gold groups. Required preservation needs a canonical hit and required priority. Compound and alternative accuracy require complete canonical groups. Education, experience, certification and responsibility require category plus group agreement. Illustration uses historical marker detection and no competing group on that source. Named unknown recovery divides matched marked names by annotated unknown groups. The abstention proxy counts missed groups with no returned reference matching the annotated statement verbatim. It can include segmentation differences.

Span validity, lexical flags and duplicates divide affected returned rows by all returned rows. Job failures divide complete failures by all cases. The legacy unsupported screen flagged Airflow, Google Cloud Platform twice and retrieval augmented generation. All four have indexed source spellings. The diagnostic member check does not replace the unchanged lexical metric or establish semantic entailment. Timing covers extraction only. The pooled 21-job local median was 0.88 ms and nearest-rank P95 was 1.80 ms, with a 12.86 ms maximum. Per-split P95 is omitted below 20 observations.

Live differences compare paired micro scores on completed cases. TP delta is the change in canonical hits, FP delta is prediction change minus TP change, and FN delta is negative TP change. Preservation checks full local records including identifiers. Acceptance counts proposals associated with final groups over traced proposals. Validation rejection counts reflect schema or grounding failures, separately from duplicates and reconciliation conflicts. The tracer limits inspection to 30 rows per response. Malformed envelopes and failed requests can lack usage or row counts. Unsupported acceptance was tested independently with adversarial fixtures.

## Case review

| Development job | Hits / expected | Remaining group issue |
|---|---:|---|
| Short DevOps | 8/8 | None, alignment retained 6/18 |
| Long DevOps | 27/28 | Coordinated Linux duty retains full text but has a narrower member |
| Data analyst | 3/4 | MosaicLens |
| Data engineer | 3/5 | PostGIS and StreamQuarry |
| ML engineer | 4/4 | None |
| AI and retrieval | 1/4 | Hyphenation mismatch, vector quantization and EmbedMill |
| Backend | 4/4 | None |
| Frontend | 3/3 | None |
| Full stack | 3/4 | RenderLeaf |
| Cloud | 4/4 | None |
| Cybersecurity | 2/4 | HIPAA and TraceQuartz |
| Business analyst | 4/4 | None |
| QA automation | 3/4 | TestKiln |
| Database administrator | 4/5 | Oracle |
| Junior software | 3/4 | ROS |

| Holdout job | Hits / expected | Remaining group issue |
|---|---:|---|
| Imaging firmware | 3/4 | FrameFoundry |
| Library research | 4/5 | CatalogKite |
| Hospital integration | 4/5 | HIPAA |
| Transit reliability | 4/5 | SignalTide |
| Climate data science | 3/4 | Forecasting lost its time series qualifier |
| Retail platform | 4/5 | CartFlare |

Rerunning the older 76 development and 20 regression jobs through the original evaluator produced 80.78% and 94.59% F1, respectively. Long DevOps improved from 89.29% to 96.43%, all spans, priorities, logical relations and four illustrative parents valid. No historical artifacts or labels were replaced.

## Provider boundary and operational verification

The live driver checks the pinned synthetic dataset, code and model, explicit switch, permission and credentials. Only selected job lines go to hybrid enrichment. Dynamic comparison can send broader eligible synthetic job lines. Neither path accepts a resume. The application maintains separate external recommendation permission. The driver caps chunks at 900 characters and ten units, three chunks and three requests per analysis, zero retries and correction rounds, 45 seconds, 30 rows and 1,024 output tokens. It spaces request starts by at least ten seconds and shares a cumulative 32-request ceiling across both modes. A low budget may leave cases incomplete. Reports cover only measured cases. Avoid comparing different subsets.

The single-writer ledger reserves before transport. Completed case JSON prevents replay. Stop after a failed smoke or a lost local group. A partial later case remains recorded and a subsequent invocation can proceed to the next job. A crash with an unresolved reservation or lock requires manual inspection before resuming. Do not discard reservations or run concurrent writers. The pending ledger contains zero reserved attempts.

Controlled transport testing recovered MosaicLens once, preserved local requirements and made no second request on replay. Thirteen adversarial proposal variants were rejected, including invalid IDs, offsets, unrelated line references, extra skills, invented constraints and invalid relationships. Duplicate submissions collapsed to one addition. Timeout, quota, malformed output, missing credentials and excessive context tests preserved local groups. No unauthorized requests or resume transmission were observed. Marker scanning covered 61 generated text artifacts at verification time. This is a limited check, not proof of anonymity. Logs and private data stay outside Git.

The first full run found seven failures from checking a certification flag before assignment. After correction, Python passed 590 offline with three skips and two cached integrations separately. Frontend passed 39, for 631 distinct automated passes. Dependency checks, OpenAPI generation, TypeScript, lint and production build succeeded. Matching differed only in timing. Scoring reports were identical. Offline plan-v2 category agreement remained 100% across three splits. No live RAG evaluation occurred.

Five Edge scenarios passed with cached MiniLM, blocked Groq transport and one synthetic stub invocation. The short analysis including model startup took 10.89 s, long 435 ms, analytics 131 ms, unauthorized hybrid 117 ms and controlled hybrid 121 ms. Evidence inspection, SQL gap, local recommendations, preview cancellation, JSON export and deletion were checked. Eighteen axe scans identified no violations. These timings include browser rendering, and no real provider latency.

## Reproduction in PowerShell

Use the existing environment with the frontend dependencies, cached MiniLM, Edge and pinned CSV present. The baseline directory in this workspace already holds the pre-change results. For a fresh paired comparison use a separate checkout of f2466b8 and run freeze then baseline there. Copy that generated baseline directory into the new checkout under outputs/phase811 before running report811. Never generate a supposed pre-change baseline with current extraction code.

```powershell
.\.venv\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='0'
$env:CAREERLENS_INTEGRATION='0'
python -m pip check
python -m pytest -q --tb=short
python -m pytest -q tests/test_taxonomy81.py tests/test_reliability811.py tests/test_evaluation811.py
$env:CAREERLENS_INTEGRATION='1'
python -m pytest -q -m integration --tb=short
$env:CAREERLENS_INTEGRATION='0'
python -m scripts.evaluate811 freeze
python -m scripts.evaluate811 current
Push-Location frontend
npm.cmd run generate
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Pop-Location
python -m scripts.browser73 --mode nlp --phase811
python -m scripts.report811
```

## Historical initial live instructions at bcb8c68 — superseded for this run

The December 19 check found no nonempty GROQ_API_KEY in the process, Windows user or machine environment. The provider reads the process environment directly and does not load .env. The configured model or default matched the expected identifier. No authentication request reached Groq. The saved ledger had zero reservations and no pending case.

In a fresh local PowerShell session at the repository root, activate the environment, then enter the key only at the masked prompt. This sets a process variable inherited by commands in this session. Keep it out of chat, command history, files and persistent Windows settings. Run only the smoke first. Do not use the offline test wrapper that removes provider credentials.

```powershell
.\.venv\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE='1'
$env:GROQ_MODEL='openai/gpt-oss-20b'
function Invoke-SyntheticEvaluation {
    param([switch]$ContinueSuite)
    $secret = Read-Host 'Groq API key' -AsSecureString
    try {
        $env:GROQ_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
        if ([string]::IsNullOrWhiteSpace($env:GROQ_API_KEY)) { throw 'Empty credential' }
        $env:CAREERLENS_LIVE='1'
        if (!$ContinueSuite) {
            python -m scripts.live811 --permission synthetic-jobs --mode hybrid --smoke --budget 1
            if ($LASTEXITCODE) { throw 'Smoke command failed' }
        }
        $path='outputs/phase811/live/hybrid/02.json'
        if (!(Test-Path -LiteralPath $path)) { throw 'No completed smoke case' }
        $case=Get-Content -LiteralPath $path -Raw -Encoding utf8 | ConvertFrom-Json
        if ($case.counts.failed -or $case.counts.partial -or $case.extraction.fallback -or
            $case.counts.invalid_spans -or $case.delta.lost.Count -or !$case.counts.requests) {
            throw 'Review the smoke result before continuing'
        }
        if ($ContinueSuite) {
            python -m scripts.live811 --permission synthetic-jobs --mode hybrid --budget 16
            if ($LASTEXITCODE) { throw 'Hybrid command failed' }
        }
    } finally {
        Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
        $env:CAREERLENS_LIVE='0'
        $secret.Dispose()
    }
}
Invoke-SyntheticEvaluation
```

Review outputs/phase811/live/hybrid/02.json locally. A completed command alone does not establish a successful provider response. After successful review, run the following in the same session. The second invocation asks for the key again and reuses the existing reservation ledger.

```powershell
Invoke-SyntheticEvaluation -ContinueSuite
python -m scripts.report811
```

Only after reviewing hybrid results and quota, use the remaining shared budget for the dynamic comparison. Its first case is the same smoke job. Stop and inspect any partial run before resuming.

```powershell
$secret = Read-Host 'Groq API key' -AsSecureString
try {
    $env:GROQ_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    $env:CAREERLENS_LIVE='1'
    python -m scripts.live811 --permission synthetic-jobs --mode dynamic --budget 32
} finally {
    Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
    $env:CAREERLENS_LIVE='0'
    $secret.Dispose()
}
python -m scripts.report811
```

## Artifacts and next decision

Under outputs/phase811, datasets/frozen.json stores labels and rules. baseline and current each hold identity.json and per-split mode results. diagnostics contains individual errors and review statements. comparisons/summary.json, comparisons/historical-*.json and performance/local.json contain summary and historical metrics. live holds availability, ledger and future sanitized traces. reports contains Python XML, frontend and browser JSON and downstream reports. screenshots contains synthetic screens.

Local review design can proceed in a separately approved phase. Keep live enrichment optional until a paired authorized evaluation establishes benefit. Do not treat small synthetic results as production readiness. Phase 8.2 has not begun.
