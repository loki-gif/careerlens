# Phase 7.4 | Semantic reliability and evaluation correctness

**Closed as implemented and live evaluated.** The baseline was clean master at 9c5ec17 with zero remotes. All 204 inventoried Phase 7.3 files retained their SHA-256 values. The user ran the revised extraction and recommendation workflows after offline verification. Closure used saved artifacts only. The prompt, annotations, scoring and validation policies were frozen.

## Current live evaluation

The saved Groq openai/gpt-oss-20b runs used no fallback. All 8 short and 23 long accepted groups passed exact source-span and lexical support checks. These checks cannot detect omitted concepts or establish correct logical grouping.

| Job and metric | Matches / returned / expected | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Short, strict and canonical | 8 / 8 / 8 | 100% | 100% | 100% |
| Historical long, strict | 4 / 21 / 28 | 19.05% | 14.29% | 16.33% |
| Current long, strict | 12 / 23 / 28 | 52.17% | 42.86% | 47.06% |
| Historical long, canonical | 13 / 21 / 28 | 61.90% | 46.43% | 53.06% |
| Current long, canonical | 13 / 23 / 28 | 56.52% | 46.43% | 50.98% |

**The long job missed the 80% precision, recall and F1 targets on both measures.** Strict wording agreement improved. Canonical matches stayed at 13 while two additional predictions increased the precision denominator. Canonical recall was unchanged and canonical F1 fell 2.08 percentage points. These results do not establish an overall semantic accuracy gain.

| Workflow | Requests | Prompt / completion / total tokens | Processing time |
|---|---:|---:|---:|
| Short | 1 | 969 / 1,521 / 2,490 | 2,522.29 ms |
| Long | 7 | 4,926 / 10,906 / 15,832 | 60,624.085 ms |
| RAG | 2 | 1,317 / 841 / 2,158 | Unreported in the recommendation artifact |

Short extraction completed with zero rejections. Long extraction returned 20 required and three preferred groups with PARTIAL_EXTRACTION. Two corrective batches and two transport retries were included in the seven requests. Recovery covered lines 4 and 8 of seven initial gaps, leaving 9, 10, 17, 19 and 32 uncovered. There were 11 rejection events, nine unresolved. The rejection rate rose from 9/30 (30%) to 11/35 (31.43%). One duplicate merged and no duplicate output remained.

Priority was correct for 23/28 (82.14%), relationship for 19/28 (67.86%) and category for 17/28 (60.71%). Eligibility was 2/2. Illustrative-list recovery was 0/4. The missing parent requirements concerned AWS, GCP, reverse proxies and load balancers. The fifth omission concerned Slack or Google Workspace. Docker and Kubernetes, DNS and HTTPS, and Jira and Confluence appeared as SINGLE duties. EC2 appeared in an ALL_OF group where the annotation expected a single member. The other seven strict misses comprised three different member wordings, three responsibility wording mismatches and one normalization mismatch. See outputs/phase74/evaluator-replay/current-devops.json for source-level decisions.

The live recommendation artifact reports actual mode rag, two accepted, zero abstained and both VALIDATED. HIGHLIGHT_EXISTING_EVIDENCE matched its eligible source. ADD_EVIDENCE_IF_TRUE had no highlight authorization and no factual highlight. This two-item smoke does not establish broader recommendation quality.

## Integrity and closure checks

Under outputs/phase74, the SHA-256 values of live/short.json, live/devops.json and live/resume.json match the current records. live/status.json and reports/summary.json are byte-identical. The replay function copies reports/verification.json into a separate verification section. Its new_live_calls value of zero describes the earlier offline snapshot. The current section records the later user-run workflows, totaling 10 requests and 20,480 tokens. A temporary replay reproduced the summary after normalizing the temporary paths. No original output was rewritten.

Closure reran tests/test_phase74.py and tests/api with 72 passes and one skip, a subset of the earlier verification. The runtime OpenAPI document matched the committed schema snapshot. Independent live holdout and length scaling remain pending.

## Proposed Phase 8.1 architecture

Start with comprehensive local skill extraction using a versioned occupational skill taxonomy and technology aliases. Deterministic phrase matching should retain source spans. Parse alternatives, mandatory compounds and illustrative lists in source context, retaining broad capabilities and linking examples without independent scoring. Optional LLM enrichment can propose interpretations. Reconcile local and enriched candidates using identity, evidence, constraints, task context and provenance, flagging ambiguity for review. Add user-editable requirement review in a subsequent subphase. This is a proposal only.

## Historical Phase 7.3 evidence

| Phase 7.3 workflow | Outcome | Requests | Input / completion tokens | Elapsed ms |
|---|---|---:|---:|---:|
| Short job | 8 accepted, 0 rejected | 1 | 830 / 1440 | 2551.49 |
| DevOps development job | 21 accepted, 9 rejected | 4 | 2701 / 7445 | 28804.734 |
| Synthetic recommendation smoke | 2 accepted, 0 abstained | 2 | 1307 / 835 | unknown |

Both extraction records identify Groq openai/gpt-oss-20b. The long job had 18 required and three preferred predictions. Its three successful batch responses all show HTTP 200 and stop. One transport retry, zero truncation corrections and zero deferrals were observed. All 32 eligible lines were processed. Eight lacked accepted references. This demonstrates why operational success alone cannot establish semantic accuracy. The earlier real-world failure has no recoverable provider-level diagnosis.

## Coordinate investigation

The React workflow submits a text field via multipart. The browser serializes newlines as CRLF. The fixture generator uses LF. FastAPI passes the decoded job to extraction without resume cleaning. source_lines counts global Unicode code points, including each CR and LF. The first short requirement begins at 50 in the submitted text and 48 in the fixture. Later differences grow with the number of newlines. Every saved reference matched the corresponding global CRLF slice exactly. No chunk shift, whitespace stripping, Unicode folding or fuzzy span search was needed. The evaluator previously indexed LF and labeled a failed slice as unsupported.

The group-v2-form-spans evaluator applies the transport transform explicitly for browser checkpoints only. It verifies bounds and source text first. A separate check requires ordered or position-verifiable terms or allowed aliases, constraint wording and relationship cues. NFC and whitespace normalization are confined to lexical comparison. Unit tests reject negative, out-of-range, chunk-relative, cleaned-text and Unicode-misaligned offsets. A supported phrase can still be the wrong abstraction or omit a required member. The check does not establish semantic entailment.

| Saved predictions | Previous valid spans | Replayed valid spans | Lexically supported | Strict P / R / F1 | Canonical P / R / F1 |
|---|---:|---:|---:|---|---|
| Short | 0/8 | 8/8 | 8/8 | 100 / 100 / 100% | 100 / 100 / 100% |
| DevOps | 0/21 | 21/21 | 21/21 | 19.05 / 14.29 / 16.33% | 61.90 / 46.43 / 53.06% |

Correcting the coordinate system left strict performance unchanged on the saved historical predictions. The separate job-v4 measurements appear above.

## Long-job error analysis

Gold IDs follow first occurrence in the original annotations. Detailed expected and predicted fields, source text, decisions, mismatches and diagnostics are in evaluator-replay/historical-devops.json.

| Decision | Gold and prediction IDs | Count |
|---|---|---:|
| Strict match | G3/R2, G5/R4, G6/R5, G12/R8 | 4 |
| Additional canonical match | G1/R1, G14/R9, G19/R12, G21/R14, G22/R15, G23/R16, G24/R17, G25/R19, G26/R20 | 9 |
| Responsibility wording | G4/R3, G8/R6 | 2 |
| Different member wording | G10/R7, G20/R13 | 2 |
| SINGLE in place of compound | G16/R10, G18/R11, G27/R21 | 3 |
| No accepted prediction | G2, G7, G9, G11, G13, G15, G17, G28 | 8 |
| Duplicate extra prediction | R18 repeats the task in R9 | 1 |

The 17 unmatched strict predictions comprise 9 normalization differences, 4 wording differences, 3 relationship errors and one duplicate. The 24 missing strict gold matches include eight absent groups on lines 4, 9, 11, 13, 15, 17, 19 and 32. Missing groups include graduate eligibility, AWS, monitoring and logging choices, CI/CD, proxy and load-balancing categories and a collaboration-tool choice. Warnings identify six arity errors, two examples and one unresolved alternative. No original rejected rows survive. Assigning individual warnings to missing gold IDs or inferring exact arity shapes would be speculative.

Across 28 expected groups the replay resolved canonical members for 13, correct relationships and categories for 17 each and priorities for 20. Duration and proficiency each matched 1/1, eligibility 1/2 and illustrative groups 0/4. Duplicate rate was 1/21. Rejected row rate was 9/30. No truncation recovery could repair normal-stop semantic mistakes in Phase 7.3.

## Implementation choices

- The job-v4 prompt uses the existing closed schema and provider settings. It separates ordered technology identities from original source wording, logical groups, examples, duration and level. No conditional schema or model parameter changes.
- Normalize conservative wrappers after verifying source wording. Keep distinct products, compatibility, professional experience and credential language. Preserve entire responsibilities where appropriate. The hybrid matcher can query the original duty for responsibility categories and retain exact member lookup.
- Repair only explicit binary forms with both operands supplied. Reject missing operands, duplicate or overlapping members and ambiguous examples. Lists of examples remain source context. Explicit SQL capabilities retain existing compound semantics. Mixed and nested logic remains limited.
- The original ArgoCD strings differed in wording and category. Both now resolve to a single identity for the repeated identical task, with first category retained, conflict recorded and both offsets preserved. Tests verify one contribution. Configure and troubleshoot tasks survive separately at extraction. The unchanged scoring policy can consolidate overlapping skill-level contributions.
- [Extraction design](EXTRACTION_RELIABILITY.md) documents shared limits. Two corrective batches at most reuse eligible global lines and priority context within the existing 18 attempts, 16 chunks and 150 seconds. Transport retry, truncation split, rejected-line repair and omission recovery are separate. A rejection on a line with another accepted row remains visible. Missing references alone do not prove omission.
- [API additions](API_CONTRACT.md) and generated TypeScript surface the counters. Initial and recovered values count validated rows before merging. Final accepted counts unique groups. The controlled browser case had 28 initial rows, one corrected row, one duplicate merge and 28 final identities. Its fourth request contained only line 3. The injected failed-batch case stayed partial.
- The old report-only function rebuilt job metrics and timings but never reconciled static status or recommendation artifacts. Both permissions also used the same browser summary path. New replay separates historical and current results and stores browser summaries by permission. Historical files are pinned by SHA-256. New job identities bind fixture, code, prompt and model. New RAG identities bind model and relevant code. An absent archive cannot establish a historical pass. Existing RAG counts cannot verify citations. New synthetic-only review records include IDs, category, reference lists, validation, eligibility, source equality, abstention codes, mode, fallback and usage. Production logging remains unchanged.

## Measurement design

Strict matches use one-to-one sorted lowercase member tuples and relationship. Canonical matches also allow conservative aliases, wrappers and terminal punctuation. Exact pairs get first choice. Same-source diagnostic associations do not earn match credit. No embeddings determine equivalence. Category, priority and constraints remain separately measured.

Precision divides matches by returned rows, recall by gold groups and F1 equals twice matches divided by their combined counts. Duplicates remain in prediction denominators. Span validity requires every reference to be valid. Support requires valid spans and at least one supporting source. Duplicate outputs use canonical identity, relation, duration, proficiency and task context. Rates use returned groups. Attribute accuracy uses all applicable gold groups with missing predictions counted as misses. Eligibility requires canonical, category and duration agreement. Illustration requires the intended group and no additional group on that source. Rejection divides rejected rows by returned plus merged plus rejected rows. Gap recovery divides filled lines by initially uncovered lines, including nonrequirements. Missing denominators yield null. Partial and failure rates use all jobs. Overall metrics retain failed jobs with zero predictions. Conditional metrics include only jobs without failures or partial status. Scripted calls consume no provider tokens.

| Dataset | Jobs | Gold | Scripted strict matches | Category accuracy | Curated strict matches |
|---|---:|---:|---:|---:|---:|
| Previous development | 20 | 126 | 126 | 100% | 2 |
| Previous role split | 18 | 90 | 90 | 93.33% | 0 |
| New synthetic role split | 12 | 108 | 108 | 99.07% | 3 |

The frozen 12-role file SHA-256 is 175A3691CC7B024F301EF9A1B5A56C8C06EE3C53EFCBA75AE230B42A3F23B007. It contains meaningful tasks, stacks, choices, examples, qualifications and different priorities without length padding. It shares annotation structures across roles. No tuning followed evaluation. Scripted replay feeds gold candidates into validation. It measures preservation, with zero nominal partial or failed jobs. Two role titles prompted review. Curated returned five groups on the new split with 60% precision, 2.78% recall and 5.31% F1. Live independent holdout performance is unknown.

## Verification and commands

Baseline 443 offline passed, three skipped, two cached integrations and 37 Vitest passed. Final 471 offline passed, three skipped, two cached integrations and 37 Vitest passed, 510 distinct passes and zero failures. Type regeneration was stable. TypeScript, lint, build, CLI and 25/25 quality checks passed. Vitest emitted a Node localStorage environment warning. Cached weights loaded offline. The original controlled Edge suite passed before changes. Final Edge passed nine scenarios and 16 automated accessibility checks. Edge, Chrome and Firefox passed all twelve local format pairs. Two controlled recommendations were validated and one eligible highlight matched its source.

Hybrid returned precision/recall stayed .94118/.96970 on development and 1/1 on holdout. Scoring precision and recall remained 1 on both splits. Controlled plan-v2 category agreement stayed 1 on all three partitions. Short weighted credit remained 6/18. No scoring thresholds or model changed.

From the root with the existing virtual environment activated, use the [full-stack guide](FULL_STACK_TESTING_GUIDE.md) for setup and browser prerequisites.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='0'
$env:CAREERLENS_INTEGRATION='0'
python -m pip check
python -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION='1'
python -m pytest -q -m integration --tb=short
python -m scripts.evaluate73
python -m scripts.evaluate74
python -m scripts.evaluate74 --holdout
python -m scripts.quality73
python -m scripts.browser73 --mode local
python -m scripts.browser73 --mode controlled --ttl 30
python -m scripts.browser73 --report-only
python -m scripts.evaluate74 --report-only
Push-Location frontend
npm.cmd run generate
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Pop-Location
~~~

Generated reports stay private under outputs/phase74. Use baseline/inventory.json, evaluator-replay/historical-{short,devops}.json, development, holdout, diagnostics/recovery.json, reports/summary.json, live/status.json, reports/*-browser.json and screenshots. Historical originals remain under outputs/phase73/live.

The user completed both development workflows below. Reuse existing checkpoints. Any future external run requires explicit approval for its scope, securely configured backend credentials and a private archive of existing checkpoints.

~~~powershell
$env:CAREERLENS_LIVE='1'
python -m scripts.browser73 --mode live --permission job
# Separate authorization required for the following scope
python -m scripts.browser73 --mode live --permission resume
$env:CAREERLENS_LIVE='0'
python -m scripts.browser73 --report-only
~~~

The live harness is restricted to the short and long development jobs or the synthetic recommendation fixture. A live holdout selection and scaling sweep require separate preparation and permission. Phase 8 has not begun.
