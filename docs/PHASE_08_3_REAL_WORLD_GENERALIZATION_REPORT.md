# Phase 8.3 | Generalization and evidence reliability

- [x] Inspect clean master d791237, existing policy, parsing, local extraction, review and retrieval.
- [x] Hash older artifacts, run regression baseline, freeze synthetic jobs and reproduce failures.
- [x] Repair document boundaries and preserve technical compounds.
- [x] Interpret generic competencies, priority, family choices and partial statements.
- [x] Separate contextual retrieval from direct evidence.
- [x] Integrate scope diagnostics and verify review, advice and browser flows.
- [x] Compare frozen suites and verify historical integrity.

Phase 8.1.1 live evaluation stays deferred. No Phase 9 work or remote publication.

## Executive summary

The local pipeline recognizes general competencies, preserves more qualification and priority information, repairs selected document boundaries and retrieves related project context conservatively. On the supplied support posting with fictional evidence, the scope expanded from 5 groups to 12. Assessable alignment decreased from 38.75% to 27.27% because the obligations and known weights changed. This analysis cannot reconstruct the private candidate score.

Started at clean master d79123736f3cb82e9a2d9e8cf31c07f13ca99d29 with no remotes. The evaluation checkpoint 1ee0f34 contains the frozen cases and the unchanged Phase 8.2 application. Parsing checkpoint dfe990a, extraction and retrieval checkpoint 409175c and application checkpoint 16b445c precede this report. Use git log for the documentation checkpoint.

## Failure diagnosis and architecture

The heading grammar missed combined key skills headings. Taxonomy lookup alone missed descriptive competencies. Example parsing required a recognized parent, and a preferred tool could displace its generic parent. The local filter also discarded preferred but not required before resolving polarity. A single shared proficiency field could misapply one level across two competencies. The extractor now handles separate explicit levels, reviewed multiword phrases and bounded family alternatives. Candidate review states retain unresolved portions. The supplied job now has 15 inspected statements, 5 excluded, 10 accepted and 12 merged groups with 7 required and 5 preferred. No interview or heading group remains.

~~~mermaid
flowchart LR
  Job --> Statements --> Taxonomy --> Phrases --> Groups
  Groups --> Review
  Resume --> Decoder --> Spacing --> Normalization --> Evidence
  Evidence --> Matcher
  Groups --> Matcher
  Review --> Matcher
  Matcher --> Quality --> Constraints --> Alignment
  Alignment --> Gaps --> Guidance
~~~

Read [interpretation](REAL_WORLD_REQUIREMENT_INTERPRETATION_GUIDE.md), [parsing](RESUME_PARSING_AND_NORMALIZATION_GUIDE.md) and [retrieval](EVIDENCE_RETRIEVAL_AND_RELATED_CONCEPTS_GUIDE.md). No new dependencies. Taxonomy 1.0.0 was rebuilt in isolation and matched byte for byte, SHA-256 `2f752a20622085e5d0916343fe91bdb278060a17b16867d741d6a71919726b3a`. The 383 concepts, 62 aliases, stable IDs, parent validation, pinned O*NET distribution, supplement, license and attribution remain unchanged. Phrase recognition and directional context rules are local code outside the inventory. New matching aliases cover Apache names and spelling variants. No calibration changes.

## Support development regression

The original user observation was 20% alignment with a different resume. The baseline replay uses fictional claims about an event pipeline, skills and support work. It reproduced the original five groups and 61.54% coverage. Weighted lower and upper points below use unchanged evidence-alignment/v1 weights 3, 1 and 1.5 for required, preferred and unspecified with contextual 0.5, mention 0.25 and learning 0.1.

| Interpretation | Baseline weight and points | Current weight and points | Current result |
|---|---|---|---|
| SQL | 1.5, 1.5–1.5 | 3, 0–3 | Practical SQL, excellent level unverified |
| Data models | omitted | 3, 0–3 | Deep understanding unverified |
| Log analysis | omitted | 3, 0–3 | Hands-on level unverified |
| Command-line tools | omitted | 3, 0–0 | Required gap |
| Python, Perl, PHP or Bash | rejected parent | 3, 3–3 | Python satisfies one-of, other languages possible |
| Ticketing systems | omitted | 3, 0–0 | Required gap |
| Jira | 1.5, 0–0 | 1, 0–0 | Preferred gap |
| Spreadsheets and office tools | omitted | 3, 0–3 | Both proficiency checks unresolved |
| Java | 1.5, 0–1.5 | 1, 0–1 | Basic level unverified |
| Code repositories | omitted | 1, 0–0 | Preferred gap |
| Kafka and Cassandra | 1, 0.05–0.05 | 1, 0–1 | Exposure unverified for both |
| Bangalore or willingness to relocate | 1, 0–1 | 1, 0–1 | Manual preference review |

Total weight rose from 6.5 to 26. Resolved weight rose from 4 to 11. Coverage changed from 61.54% to 42.31%. Assessable alignment changed from 1.55/4 to 3/11. Bounds changed from 23.85–62.31% to 11.54–69.23%. All eight expected unresolved proficiency checks produced qualification gaps. The manual condition still contributes unresolved weight. Zero relocation willingness was inferred.

## Frozen data and evaluation rules

scripts/jobs83.txt contains one supplied development posting, 23 synthetic development jobs and 16 separate synthetic holdout jobs. A single author prepared annotations before production changes, SHA-256 `8b45357e4705991fee149145e27a97c8f381462ff7bd41a31c0722a83d521527` for the local file. No independent human adjudication. The holdout was frozen and measured at baseline, not externally blind. Shared vocabulary, short jobs and common templates make these results optimistic. Follow-up corrections used development examples and a historical development regression, without changing annotations or tuning to holdout errors.

Lines after a tilde encode priority, members separated by & or | and optional level or duration. A slash with surrounding spaces separates groups. Canonical matches require one unused prediction with the same sorted, case-folded members after the evaluator's small alias mapping and a quoted source within the expected statement. Strict also requires exact ordered member spellings, relationship, priority and annotated qualifier. It does not compare category or every display-label character. Precision divides hits by predictions and recall by gold groups. F1 is their harmonic mean. Priority and relationship accuracy are conditional on canonical matches. Qualification retrieval uses annotated level or duration, independently of category. Span validity compares source quotes to exact nonempty original slices. Negative line errors count unannotated source lines producing a group. Scope correctness requires matching every group and priority and relationship with no extras. Repeated equivalent predictions are counted within each job by members, relationship, duration and level.

| Split | Gold | Predicted | Strict P/R/F1 % | Canonical P/R/F1 % |
|---|---:|---:|---|---|
| Development original | 76 | 43 | 48.84 / 27.63 / 35.29 | 86.05 / 48.68 / 62.18 |
| Development current | 76 | 75 | 97.33 / 96.05 / 96.69 | 100 / 98.68 / 99.34 |
| Holdout original | 40 | 25 | 52 / 32.5 / 40 | 84 / 52.5 / 64.62 |
| Holdout current | 40 | 40 | 97.5 / 97.5 / 97.5 | 100 / 100 / 100 |

| Measure | Development before → after | Holdout before → after |
|---|---|---|
| Generic groups recovered | 3/37 → 37/37 | 4/22 → 22/22 |
| Priority | 24/37 → 74/75 | 15/21 → 40/40 |
| Relationship on matches | 37/37 → 75/75 | 21/21 → 40/40 |
| Mandatory compounds | 6/9 → 9/9 | 2/6 → 6/6 |
| Choices | 5/7 → 7/7 | 4/5 → 5/5 |
| Illustrative parent | 1/1 → 1/1 | 1/1 → 1/1 |
| Preferred tool | 0/2 → 2/2 | 0/1 → 1/1 |
| Annotated duties by identity | 2/3 → 3/3 | 1/1 → 1/1 |
| Level or duration | 3/13 → 13/13 | 1/5 → 5/5 |
| Exact nonempty spans | 43/43 → 75/75 | 25/25 → 40/40 |
| Omitted groups | 39/76 → 1/76 | 19/40 → 0/40 |
| Negative lines with output | 2/42 → 0/42 | 1/20 → 0/20 |
| Fully matched job scopes | 1/24 → 22/24 | 0/16 → 16/16 |
| Duplicate groups | 0/43 → 0/75 | 0/25 → 0/40 |
| Partial flags per candidate | 0/91 → 0/74 | 0/48 → 0/40 |

Partial detection is exercised separately with a coordinated unknown in the browser and tests. The baseline had no partial flag. Zero flags cannot establish completeness. Development missed Zendesk and inherited a required priority where the annotation expected unspecified. The holdout's strict mismatch is retained. No claims of independently sourced real-world accuracy.

### Historical comparisons and ablations

Original metrics74 matching on unchanged historical annotations gave identical canonical F1 before and after. Phase 8.1 development 80.78%, holdout 94.59%, Phase 8.1.1 development 91.02%, holdout 86.27%. Long DevOps stayed at 27/28, 96.43% F1. An intermediate drop to 26/28 exposed an erroneous second obligation after a tool's purpose cue. A general purpose-clause rule restored it. Disabling phrase extension on development recovered 38 instead of 75 canonical groups. Disabling product links recovered 8 instead of 10 relevant records. These are conditional comparisons. Heading, priority, reconstruction and grouping changes were not individually randomized or fully factorial.

## Document and retrieval findings

The first textual PDF preserved a physical hyphen but the old cleaner removed it. A separate positioned PDF lost spaces at decoding. Removing spaces before all periods also damaged .NET boundaries. The old skills parser split comma continuations before capitalized names. Separate bullets could be combined and a labeled subtitle could replace a title. Five synthetic files share nine expected statements across TXT, DOCX, one-page, two-page and typeset-style positioned PDF. The extra sequential two-column probe reconstructed 9/9 on the current pipeline.

| Check | Before | After |
|---|---:|---:|
| Technical substring checks | 65/70 | 70/70 |
| Exact whitespace probes | 8/10 | 10/10 |
| Exact evidence and correct section | 29/45 | 45/45 |
| Project evidence with correct title | 14/20 | 20/20 |
| Missing exact statements | 16/45 | 0/45 |
| Duplicate text | 0/50 | 0/45 |

On the short damaged Kafka example the project lost the lexical hit but similarity was 0.4524, narrowly above 0.45. The longer damaged probe scored 0.3164 and was omitted. Repair yielded 0.3589 and a related candidate via the compatibility rule. The original private resume's exact failure stage remains unknown. No threshold change or native experience credit was needed.

Twelve synthetic query pools have ten relevant records across ten positive queries. Each pool contains one or two statements, so top three is a cap, not a competitive ranking benchmark. Micro precision at up to three was 8/8 → 10/10. Recall and positive query coverage were 8/10 → 10/10. Reciprocal rank averaged over all 12 queries rose from 0.667 to 0.833. Practical direct retrieval held at 4/4. Related retrieval rose from 2/4 to 4/4. Irrelevant candidates were 0/8 → 0/10. Quality classification on retrieved relevant records was 8/8 → 10/10 including one mention and one learning case. Unsupported positive decisions were 0/8 both times. Direct practical recall had no measured headroom. Related visibility improved, while improvement in direct practical ranking remains unproven.

## Verification, privacy and performance

- Baseline offline 618 passed and three skipped, cached MiniLM 2 passed and frontend 47 passed. Final offline 654 passed, zero failed and three skipped. Both cached integrations passed separately with 655 deselected. Live synthetic provider evaluation remained deferred. All 47 frontend tests passed. pip check, OpenAPI regeneration, generated types, TypeScript, ESLint and production build succeeded. Schema regeneration required no contract shape changes.
- Controlled Edge completed 12 scenarios across support, alternatives, preferred examples, long DevOps, analytics, wrapped PDF, related evidence, partial correction, atomic gaps, eligibility, local advice and mobile review. Some assertions inspect HTTP responses inside the workflow. No overflow at 1440, 1024, 768 and 375 pixels. Ten axe scans at 1440 and 375 detected zero violations. Twenty screenshots. Other browsers and assistive technologies were not evaluated here.
- All seven Phase 8.2 replays matched clean calculations, preserved original evidence, rejected stale approvals and rolled back injected failures. Existing plan-v2 validation, citations, API consent and local recommendation tests passed. No live Groq calls. Guarded replays and browser counters recorded zero external requests. A targeted scan of 119 text artifacts found zero key or preview-token signatures. This is not comprehensive secret detection. All 791 earlier output files matched the baseline inventory.
- Initial fixture generation used an unsupported reader-side page replacement. Attaching the page to a writer corrected it. Round-trip tests exposed the .NET whitespace issue. A regression test caught preferred but not required being filtered. Both were fixed before final verification.

Observed workstation milliseconds, three Torch threads. Parsing and extraction rows use medians. First and second end-to-end measurements are single observations, including cached weight loading on first use.

| Stage | Before | Current |
|---|---:|---:|
| PDF extraction, 3 | 8.05 | 1.53 |
| Normalization, 5 | 0.041 | 0.041 |
| Evidence construction, 5 | 0.69 | 0.96 |
| Local extraction, 40 | 0.41 | 0.44 |
| Taxonomy load / compile | 1.71 / 19.52 | 1.82 / 19.94 |
| Hybrid retrieval including encoding, 12 | 13.17 | 12.39 |
| First analysis | 4760.19 | 3809.11 |
| Warm analysis | 57.40 | 64.66 |

A separate warm two-query semantic matrix took 36.02 ms median over four runs. Seven revision applications took 2.52–19.02 ms. I/O cache state and concurrent test workloads differ. Do not infer scalability or causal speedups.

## Reproduction

Use the existing Windows workspace, Python environment, installed frontend dependencies, Edge and cached weights. Use a disposable PowerShell session. Run the baseline command only against checkpoint 1ee0f34 with the unchanged original application, before production edits. Never regenerate baseline in the current tree. The current replay requires the preserved ignored manifest, original job file bytes, baseline metrics, synthetic documents and local pinned O*NET source. A fresh clone cannot attest to prior ignored artifacts. The historical inventory covers files under outputs outside phase83.

~~~powershell
# Original evaluation checkpoint only
$env:HF_HUB_OFFLINE = '1'
$env:CAREERLENS_LIVE = '0'
Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
& .\.venv\Scripts\python.exe -m scripts.evaluate83 baseline
~~~

Run the current checks at the repository root.

~~~powershell
$p = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:HF_HUB_OFFLINE = '1'
$env:CAREERLENS_LIVE = '0'
$env:PYTHONUTF8 = '1'
Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
Remove-Item Env:CAREERLENS_INTEGRATION -ErrorAction SilentlyContinue
git status -sb
git log -6 --oneline
@(git remote).Count
& $p -m pip check
& $p -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION = '1'
& $p -m pytest -q -m integration --tb=short
Remove-Item Env:CAREERLENS_INTEGRATION
& $p -m scripts.evaluate83 current
& $p -m scripts.verify83
& $p -c "from backend.app.main import app; import json,pathlib; pathlib.Path('docs/openapi.json').write_bytes((json.dumps(app.openapi(),sort_keys=True,indent=2)+'\n').encode())"
Push-Location frontend
npm.cmd run generate
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Pop-Location
& $p -m scripts.browser73 --mode nlp --phase83
& $p -c "from scripts.evaluate83 import *; assert inventory()==json.loads((ROOT/'baseline/identity.json').read_bytes())['files']"
git diff d791237 HEAD --check
git status -sb
~~~

See outputs/phase83/baseline and current for metrics.json, ms.json, parsing, retrieval, support.json, kafka.json, development.json and holdout.json. See comparisons, diagnostics, taxonomy, documents, performance, ablation, review and reports for additional checks. Screenshots in outputs/phase83/screenshots use support, related, partial, revision or advice followed by the viewport width. All generated artifacts are ignored.

## Acceptance and limits

Safety, scoring preservation, review compatibility, historical integrity, targeted parsing, support extraction and controlled browser objectives passed in exercised cases. Holdout targets for canonical precision, recall, F1, priority, relationship and span validity were met on this synthetic split. Direct practical retrieval remained unchanged. Independent reviewer agreement, broad real-world generalization, challenging multi-candidate ranking, OCR, arbitrary column layouts and complete Boolean interpretation are unverified or unsupported. Next collect independently annotated, consented examples with hard negatives, longer job prose and diverse layouts. No Phase 9 work started.
