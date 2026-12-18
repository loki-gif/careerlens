# Phase 8.1 | Local and hybrid extraction, 18 December 2026

## Scope and audit

Resumed master at 634a52effe1d840f7cea790ca58a5274be82c318 with the interrupted taxonomy and initial parser files present. Preserved those changes. The starting regression was 471 offline Python passes with three skips, two cached integrations, and 37 frontend passes, 510 distinct passes. The Phase 7.4 long run was partial, missed illustrative parents and spent seven provider requests. The 15-skill curated fallback remained narrow.

Local checkpoints include 9054ea1 (taxonomy), 69109fc (parser and enrichment), 6883fb8 (API and client), and 1321271 (evaluation, fixtures and browser). Repository had no remotes. No publication or provider evaluation. The [taxonomy guide](SKILL_TAXONOMY_GUIDE.md) documents O*NET 31.1, attribution, the local supplement, selection and verification. Read [local NLP architecture](LOCAL_NLP_ARCHITECTURE.md) for statement processing and [hybrid operation](HYBRID_EXTRACTION_GUIDE.md) for the optional Groq boundary. The application requires no taxonomy download. CLI and API defaults remain curated. React supports Local NLP and Hybrid NLP + AI, displays local and external counts, reasons, conflicts, unknowns and source statements. The configuration endpoint exposes availability and version.

## Methods

The 76-case comparison pool combines 15 original jobs, five original holdout jobs, 20 Phase 7.3 cases, 18 Phase 7.3 role cases, 12 Phase 7.4 role cases and six new development fixtures. Some historical job structures recur at different lengths. This entire set is development evidence. Existing labels were retained. The first source of a repeated legacy line supplies the diagnostic gold reference. Explicit duration or proficiency fields count only where annotated.

The 20-job synthetic holdout was authored separately after local rules stabilized. It contains 116 expected groups across software, infrastructure, operations, data and other roles, including a longer airport release posting. A single author and familiar wording can bias results. It has no external annotator or public job distribution. No production changes followed inspection. Holdout fingerprint including labels and half-open offsets is `8409ebf421f5ee0f0e53e6e3a2a4acd73002a8038640500cace0a9d19ba10e36`. The freeze also records source file hashes, evaluator and taxonomy identity. New revisions need a separate evaluation record. An independent holdout helps reveal errors hidden by development tuning. Once inspected, reserve this one for regression.

Fixture syntax uses # for case titles, @ for context, and :: before a verbatim statement. R/P/U encode priority. T/P/E/B/R/D/C/S/O encode technical, platform, experience, education, responsibility, domain, certification, soft and other. & and | mark mandatory and alternative members. Slash fields record duration and level. Semicolons separate groups. Question marks annotate review targets. Four invented tool requirements in the holdout count toward recall even if correctly deferred. Only job text reaches the extractor.

### Measurement definitions

We retained group-v2-form-spans from scripts/metrics74.py. Strict means one-to-one equal sorted lowercase members and relationship. Canonical applies the historical identity mapping with narrower normalization for education and credentials. Exact matches take precedence. Same-source links diagnose errors and never count as group hits. Priority, category, relationship and other attribute comparisons can use those links. They divide by all applicable gold groups, including missing ones. Eligibility requires a group hit, category and duration agreement. ALL_OF and ANY_OF accuracy require complete canonical group hits. Illustration uses historical markers such as, e.g. and including and requires a hit without competing predictions on that source. Like cases have separate unit coverage.

Precision divides hits by predictions, recall by expected groups, F1 is twice hits divided by their combined counts. Pooled counts give micro results. Macro averages per-job F1. Member metrics compare canonical multisets ignoring groups. Failures count as empty predictions. Conditional metrics remove failed and partial cases. A zero denominator is undefined. Every run here completed, including review decisions. Completion is independent of completeness.

Span validity checks every returned source slice against the actual input. Legacy lexical support also checks member terms, connectors and constraints. Unsupported and duplicate rates divide flagged rows by returned groups. These are screening signals. A wrong task can pass lexical checks and an alias can fail. Alias diagnostics compare expected canonical labels for alternative spellings found by the index in gold sources. Ambiguous extras count predictions of ambiguity-marked concepts without matching source and member text over such predictions. Unknown recovery counts named review targets found in review statements. Review and ambiguity rates divide by all statements including exclusions. Runtime excludes evaluation and file writing. Browser timing includes submission through overview rendering.

## Measured results

Strict and canonical group metrics coincided for full local on both sets.

| Pool | Hits / returned / gold | Precision | Recall | F1 | Macro F1 | Member P / R / F1 |
|---|---|---|---|---|---|---|
| Development | 309 / 360 / 410 | 85.83% | 75.37% | 80.26% | 82.20% | 90.08 / 77.92 / 83.56% |
| Holdout | 105 / 107 / 116 | 98.13% | 90.52% | 94.17% | 93.14% | 98.48 / 91.55 / 94.89% |

| Local measure | Development | Holdout |
|---|---:|---:|
| Priority | 87.80% | 91.38% |
| Relationship | 86.59% | 91.38% |
| Category | 54.88% | 79.31% |
| Mandatory groups | 92.06% | 100% |
| Alternatives | 71.23% | 85.71% |
| Illustration | 52.63% | 100% |
| Duration / proficiency | 100 / 100% | 100 / 100% |
| Education / credentials | 6.67 / 100% | 50 / 100% |
| Eligibility / responsibility | 79.17 / 24.64% | 87.50 / 100% |
| Exact spans | 360/360 | 107/107 |
| Lexical flags | 6/360 | 2/107 |
| Alias agreement / unknown review | 6/6 and 1/1 | 5/5 and 4/4 |
| Ambiguous extras | 1/36 | 0/9 |
| Statements for review | 60/3025 | 38/224 |
| Ambiguous statements | 5/3025 | 5/224 |

No duplicate outputs, partial jobs, failures, external calls, input or output tokens, provider retries, deferrals or corrections in either local run. Conditional metrics equal overall results. Small subgroup denominators limit interpretation.

### Ablation

An ablation measures the effect of adding stages on identical cases. Lookup emits individual mentions, retaining segmentation and basic input filtering. Context adds exclusions and disambiguation. Relationship adds grouping and unknown safeguards. Full adds qualification and fallback task rules. These are cumulative stages, so changes cannot be attributed to a single regex. Hybrid here had permission off.

| Pool and layer | Canonical P / R / F1 % | Unmatched predictions | Relationship % | Mean ms/job |
|---|---|---:|---:|---:|
| Development curated | 35.56 / 3.90 / 7.03 | 29 | 3.90 | 2.82 |
| Lookup | 29.35 / 31.71 / 30.48 | 313 | 36.59 | 11.72 |
| Context | 30.66 / 31.71 / 31.18 | 294 | 36.59 | 7.86 |
| Relationship | 95.22 / 58.29 / 72.31 | 12 | 60.24 | 8.94 |
| Local | 85.83 / 75.37 / 80.26 | 51 | 86.59 | 7.93 |
| Hybrid offline | 85.83 / 75.37 / 80.26 | 51 | 86.59 | 7.28 |
| Holdout curated | 52.17 / 10.34 / 17.27 | 11 | 10.34 | 0.92 |
| Lookup | 50.79 / 55.17 / 52.89 | 62 | 55.17 | 1.78 |
| Context | 54.24 / 55.17 / 54.70 | 54 | 55.17 | 2.18 |
| Relationship | 100 / 75 / 85.71 | 0 | 75 | 2.87 |
| Local | 98.13 / 90.52 / 94.17 | 2 | 91.38 | 2.93 |
| Hybrid offline | 98.13 / 90.52 / 94.17 | 2 | 91.38 | 2.56 |

The largest gain came from representing groups. Adding qualifications and duties recovered more groups at the cost of precision. Median warm local times were 3.05 and 1.72 ms. A fresh process measured 3.38 ms loading and 47.51 ms indexing 445 surfaces. Instrumented peak Python allocation was 1,587,816 bytes, excluding full process and MiniLM memory. The compiled file used 71,890 bytes. Single workstation timings vary.

### Short and long regressions

Short local achieved 8/8 with five required, three preferred, all priorities and spans valid. Synthetic resume alignment remained 6/18. Curated returned zero short groups.

| Long run | Strict F1 | Canonical P / R / F1 % | Requests / tokens |
|---|---:|---|---|
| Historical 7.3 dynamic | 16.33% | 61.90 / 46.43 / 53.06 | 4 / 10146 |
| Historical 7.4 dynamic, partial | 47.06% | 56.52 / 46.43 / 50.98 | 7 / 15832 |
| Curated | 13.33% | 100 / 7.14 / 13.33 | 0 / 0 |
| Local | 89.29% | 89.29 / 89.29 / 89.29 | 0 / 0 |

Historical results are preserved snapshots, not fresh calls. Long local returned 28 groups, all spans, priorities and relationships correct, 25 canonical hits, 15 category agreements, four illustrative parents versus zero in 7.4, no duplicate contributions detected. R2 expands IT through the recorded education alias and fails the older lexical audit. Review supports the expansion but the automated zero-flag target remains open. R4 and R26 retain duties in source while their member labels lose task wording. EC2 remains one duty with its documentation clause. R14 has two references. No parent example is scored separately.

The following table gives exact accepted labels and offsets in the Python synthetic fixture. R1–24 are required and R25–28 preferred. Full statements, member sets and decisions are in diagnostics/devops.json.

| ID | Accepted text | Half-open offsets |
|---|---|---|
| R1 | Experience | 48–79 |
| R2 | Computer Science or Information Technology | 80–134 |
| R3 | Immediate full-time availability | 135–180 |
| R4 | Linux | 181–249 |
| R5 | Docker and Kubernetes | 250–321 |
| R6 | Terraform or CloudFormation | 322–372 |
| R7 | AWS | 373–433 |
| R8 | GCP | 434–498 |
| R9 | CloudWatch or Prometheus | 499–577 |
| R10 | Grafana and Alertmanager | 578–652 |
| R11 | Loki or Splunk | 653–734 |
| R12 | Diagnose failed deployments with logs and metrics | 735–785 |
| R13 | GitHub Actions or Jenkins | 786–843 |
| R14 | ArgoCD | 844–897, 1445–1498 |
| R15 | reverse proxies | 898–953 |
| R16 | DNS and HTTPS | 954–1023 |
| R17 | load balancers | 1024–1067 |
| R18 | firewalls and security groups | 1068–1132 |
| R19 | IAM | 1133–1192 |
| R20 | EC2 | 1193–1245 |
| R21 | Document incident timelines and root cause analysis | 1246–1298 |
| R22 | communication | 1299–1349 |
| R23 | problem solving | 1350–1410 |
| R24 | Participate in on-call rotations | 1411–1444 |
| R25 | gRPC | 1525–1575 |
| R26 | SSL | 1576–1613 |
| R27 | Jira and Confluence | 1614–1651 |
| R28 | Slack or Google Workspace | 1652–1701 |

## Error analysis and limitations

Development missed 101 strict groups including 50 without a prediction, 43 duty wording differences, five relationship differences, two qualification mismatches and one other wording mismatch. Action-led tool duties frequently become RESPONSIBILITY where the gold labels a platform. This conservative choice affects downstream review and explains part of the category deficit. Historical repeated templates amplify errors.

Holdout missed ten groups entirely, including the four invented tools, Oracle or SQL Server, HIPAA, insurance underwriting, PostGIS, Zephyr RTOS and ROS. An engineering field lost the Electrical qualifier, even though the relationship was preserved. The second extra was “Support requests peak before exams”, mistaken for an instruction. The lexical flags concern Google Cloud Platform and Airflow alias expansion. These findings remain in the evaluation. Do not tune to this holdout. Provisional aggregate, relationship and span targets passed. No live hybrid claim can be made. Real job accuracy, enrichment yield and generalization remain open.

## Regression, reproduction and artifacts

From the repository root with Python 3.13, npm and locally available MiniLM and Edge, run the following. Install commands are setup instructions for a fresh environment. Verification used the existing environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Push-Location frontend
npm.cmd ci
Pop-Location
```

```powershell
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='0'
$env:CAREERLENS_INTEGRATION='0'
python -m pip check
python -m scripts.build_taxonomy
python -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION='1'
python -m pytest -q -m integration --tb=short
$env:CAREERLENS_INTEGRATION='0'
python -m scripts.evaluate81 freeze
python -m scripts.evaluate81 development
python -m scripts.evaluate81 holdout
python -m scripts.evaluate81 development --report-only
python -m scripts.evaluate81 holdout --report-only
python -m scripts.report81
Push-Location frontend
npm.cmd run generate
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Pop-Location
python -m scripts.browser73 --mode nlp
```

Python passed 554 offline with three skips. Two cached integrations passed separately. React passed 39 tests. Zero failures. Pip check, generation, type checking, lint and build passed. Matching returned precision/recall stayed 94.12/96.97% development and 100/100% holdout. Scoring reports were identical. RAG category agreement stayed 100% on three offline splits. RAG identities, counters and timings changed, so no byte equality is claimed. A baseline model lookup attempted unauthenticated Hub access before offline execution was enforced. Later model runs used the local cache. No live Groq run was authorized. All 371 inventoried Phase 7.3 and 7.4 files were unchanged.

The first Edge attempt timed out during dependency preparation. A development reload interrupted the next request. The final run passed all five scenarios with cached MiniLM, a blocked provider transport and a synthetic stub. Short took 11.59 s including cold model initialization, long 779 ms warm, analytics 247 ms, unauthorized hybrid 179 ms, approved controlled hybrid 207 ms. Verified requirement expansion, evidence dialog, SQL gap, local recommendations, preview cancellation, JSON export and deletion with subsequent 404. One controlled job invocation, zero external recommendations. Screenshots at 1440, 1024, 768 and 375 px with overflow checks. Axe reported no violations on 18 scans at the largest and smallest widths. No full accessibility or cross-browser claim.

Ignored outputs live under outputs/phase81. baseline contains the archive inventory and historical replay. taxonomy/validation.json records counts and memory. development and holdout contain per-mode source decisions. holdout/freeze.json fixes inputs. ablation contains split and overall counts. diagnostics contains source-level errors. reports/comparison.json joins historical and new results when the local archive is available. reports also contains python.xml, model.xml, frontend.json and nlp-browser.json. performance and screenshots contain local timing and visual evidence. Replaying summaries requires the corresponding local files. Do not overwrite or relabel earlier historical runs.

Phase 8.2 can build on this read-only provenance with validated user edits and safe recomputation. Handle category disagreement, incomplete scope, eligibility and task specificity explicitly before giving edited scores or advice. No editing, persistence, training, calibration or deployment was introduced.
