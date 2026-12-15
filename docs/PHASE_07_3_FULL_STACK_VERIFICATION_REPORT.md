# Phase 7.3 | 15 December 2026

**Local and controlled verification passed. Live verification remains pending.** Clean master started at 60dfed2 with zero remotes. No publication. See the [testing guide](FULL_STACK_TESTING_GUIDE.md) for commands, [extraction design](EXTRACTION_RELIABILITY.md) for limits, provider references and diagnosis, and [quality guide](EVIDENCE_QUALITY_GUIDE.md) for decision rules.

## Regression baseline

| Suite | Before | After |
|---|---:|---:|
| Offline pytest | 412 passed, 3 skipped | 443 passed, 3 skipped |
| Cached MiniLM | 2 passed | 2 passed |
| Vitest | 31 passed | 37 passed |
| Independent sum of passing tests | 445 | 482 |

Zero failures in these final runs. Integration selection deselected 413 before and 444 after. Separate pip check, client generation, strict TypeScript, lint, production build and legacy Edge smoke passed. Type regeneration was stable. Historical datasets and results were retained. Rerunning the earlier suites yielded the same headline metrics.

| Historical metric | Development | Holdout |
|---|---:|---:|
| Curated group precision / recall | .64706 / .25 | undefined / 0 |
| Hybrid returned precision / recall | .94118 / .96970 | 1 / 1 |
| Scoring precision / recall | 1 / 1 | 1 / 1 |
| Controlled recommendation agreement | 16/16 | 10/10 and 14/14 additional |

## Incident and benchmark

The exact 4,406-character failure remains unexplained. A synthetic 4,474-character job reproduced the local vocabulary gap. Only communication and problem solving survived, with null assessable alignment, zero assessment coverage and a 0–100% uncertainty range. The old controlled provider replay lost two grounded rows for graduate eligibility and 0–2 years. The revised replay preserved 28 groups across three batches including repeated ArgoCD provenance. The short 192-character job returned eight in one request before and after. Four contextual matches still yield 6/18. No scoring constants changed.

Scripts freeze labels before extraction. Scripted returns those labels by line. This tests batching, validation, merge and provenance with perfect supplied candidates. Six role templates recur across lengths, with company filler often excluded upstream. Two additional development jobs test sparse and dense DevOps content. Holdout separates roles but shares structure. Length in characters is approximate and does not control token volume.

| Target characters | Dev correct / expected | Holdout correct / expected | Dev curated hits |
|---:|---:|---:|---:|
| 200 | 23/23 | 15/15 | 0 |
| 1,000 | 15/15 | 15/15 | 0 |
| 2,500 | 15/15 | 15/15 | 0 |
| 4,500 | 43/43 | 15/15 | 2 |
| 8,000 | 15/15 | 15/15 | 0 |
| 15,000 | 15/15 | 15/15 | 0 |

Each ordinary band has three jobs per split. Development has four in the first and fourth bands. Match a unique sorted case-insensitive skill set plus relationship per job. Precision divides correct by returned, recall by expected and F1 equals twice correct divided by total returned plus expected. Category and priority use matched groups. Relationship, explicit duration, proficiency, examples and eligibility use applicable expected groups. Grounding checks every cited slice per returned group. Unsupported here means missing or inconsistent slices. It cannot detect every unsupported inference in a real statement.

All 20 development and 18 holdout jobs finished in both modes without nominal errors or partial states. All-job and processed-only figures coincide. Scripted precision, recall, F1, grounding, priorities and relationship recovery reached 1.0, with zero duplicates and unsupported spans. Category accuracy was 1.0 and .9333 respectively. Curated returned two correct groups of 126 expected (precision 1, recall .01587, F1 .03125) and zero of 90 (18 grounded individual predictions, precision, recall and F1 zero). These figures reflect whole groups and a deliberately challenging vocabulary. Injected failures were evaluated separately. No live accuracy, cost, quota recovery or provider scaling measurements are available.

Evidence regression went from 20/25 to 25/25 and macro F1 .8655 to 1.0. Final precision, recall and F1 were 1.0 for each of demonstrated (6), contextual (9), mention (2), learning (3), negated (2) and insufficient (3). Three false demonstrations fell to zero, two attribution errors and one substitution. Two concrete actions were recovered. Small in-sample counts preclude generalization.

## Product and verification

The UI surfaces method, fallback, scope, warnings, limited vocabulary, source references, quality explanations, recovery and partial outcomes. Null alignment has no positive chart. Runtime checks complement generated types by validating incoming HTTP payloads, references and ranges. API v1 remains in place. Clients should tolerate additional metadata and error codes. No editable requirements shipped.

Local Edge, Chrome and Firefox passed TXT/TXT, PDF/PDF, DOCX/DOCX and PDF/DOCX. Each lab analysis had two requirements, 50% alignment and full assessment coverage. Edge also verified NO_PDF_TEXT and ENCRYPTED_PDF. The second invalid upload required removing the retained first file. The corrected test passed. Local guidance, preview cancellation, evidence navigation, export with matching ID and alignment and deletion were exercised. The controlled Edge suite covered inadequate, short, long, failed middle batch, malformed JSON (502), cancellation, controlled recommendations and expiry. Two controlled selections were accepted. A 30-second poll cleared the report before reload in the initial test. The corrected assertion verified redirection and 404.

Privacy tests exercised missing or tampered authorization, sensitive input boundaries and preview binding. Authorization covers the approved context only. A race occurs when responses arrive in a different order than requests. Tests cover late completion, parallel records, competing recommendation writes and deletion while work is running. Browser cancellation cannot retract already sent data. Keep this unauthenticated single-worker app private.

Edge checked horizontal overflow at 375, 768, 1024 and 1440 pixels. Controlled axe checks returned zero violations on 14 state/width pairs. Local recommendation and preview scans also passed. Inspect the screenshots alongside the legacy smoke captures. This is sampled automation, without full screen-reader, keyboard, clipboard or WCAG certification. No Safari or real phone run.

## Timings and artifacts

Backend smoke in milliseconds recorded startup 4092.55, health 2.74, first analysis 8910.03, warm analysis 31.60, evidence 2.61, recommendations 144.56, preview 17.22, export 3.13 and delete 1.66 followed by 404. Cold execution loads cached model weights into memory. Warm execution reuses them. Controlled medians over three runs were 236.71 ms short, 580.83 ms long, 406.54 ms partial and 215.22 ms recommendation. Browser timings include repeated attempts and machine load. These are local observations without external latency.

Under outputs/phase73 see baseline/reproduction.json, baseline/summary.json, extraction/{development,holdout}/{controlled,curated}.json, evidence-quality/results.json, reports/{controlled,local}-browser.json, reports/summary.json, reports/vitest.json, screenshots, traces, performance and live/status.json. Generated artifacts stay private. Prioritize independent realistic annotations, authorized live scaling, editable review and recommendation usefulness in Phase 8. Real provider reliability and deployment readiness remain open.
