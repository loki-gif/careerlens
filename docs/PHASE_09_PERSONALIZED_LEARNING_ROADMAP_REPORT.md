# Phase 9 | Personalized learning roadmap

Starting point c3b5fb8 on master. No remote. SHA-256 inventory in outputs/phase9/baseline/history.json.

## Implementation checklist

- [x] Freeze development and holdout annotations. Validate original resources and graph.
- [x] Implement deterministic classification, selection, prerequisites, scheduling and projects.
- [x] Bind API progress and export to revision and expiry.
- [x] Generate contracts and implement the React workflow.
- [x] Evaluate synthetic plans, regressions, accessibility and history. Publish guides.

## Implementation

The planner is deterministic and offline. Open Learning Roadmap after analysis or requirement review. Generation requires a button press. The planner consumes the current scored members, priority, relationships, qualification states and references. It never updates evidence, match quality, alignment, recommendation permissions or the taxonomy. No roadmap LLM integration was added. The existing recommendation workflow remains separate.

- [Architecture and five workflow diagrams](LEARNING_ROADMAP_ARCHITECTURE.md) cover classification, prerequisites, ranking, scheduling, progress and revision invalidation.
- [Catalog governance](LEARNING_KNOWLEDGE_BASE_GUIDE.md) covers project-authored practice resources, scope and provenance.
- [User guide](ROADMAP_USER_GUIDE.md) covers preferences, milestones, progress, export and temporary storage.
- [API contract](API_CONTRACT.md) and [OpenAPI](openapi.json) cover GET and POST roadmap, PATCH task and GET export. POST confirms preference changes. The existing path-count test now requires the three new paths in addition to the old 13.

Checkpoints d632642 (catalog and annotations), 1d59fe4 (planner), 13545ee (API and generated contracts), 1bf767f (React workflow, limits and scheduling fixes) and the final verification and documentation commit. Run git diff --name-status c3b5fb8 HEAD for the exact change list.

## Scheduled example

The frozen graduate support job uses the earlier application-support description with synthetic Python and SQL mentions, related event infrastructure and limited supporting evidence. This is a generated example, not a private candidate assessment. See outputs/phase9/roadmaps/0.json.

| Week | Practice | Hours |
|---|---|---:|
| 1 | SQL join and owner totals (3), command-line filtering (2) | 5 |
| 2 | Data modeling (2), incident timeline (2), office brief (1) | 5 |
| 3 | Finish brief (1), spreadsheet pivot (2), incident ticket (2) | 5 |
| 4 | Python CSV parser and tests (3), application support toolkit (2) | 5 |

The project combines Python, SQL and command-line outputs into a reproducible incident example. Python is the only scripting alternative selected. Relocation stays manual. Preferred Jira, Java, repository work, Kafka and Cassandra are deferred. The plan defers optional SQL depth to fit core work. No completed project, proficiency or hiring outcome is inferred.

During development, automatic SQL depth initially displaced ticketing. A second scheduling check exposed preferred extras using the final integration slot. The final policy protects required exercises, distinguishes explicit Docker Compose from optional Docker depth and reserves integration time ahead of preferred extras when compatible outputs exist. Regression tests cover each boundary.

## Measurements and interpretation

scripts/cases9.txt froze job inputs and expected labels before the planner. Five development and five holdout roles cover support, DevOps, data analysis, data engineering, backend, full stack, AI, cybersecurity, QA and service management. The support input references historical fixtures with synthetic edits defined in scripts/evaluate9.py. The same author designed both splits and holdout outputs were visible during development. This is a regression suite, not an independent educational evaluation.

| Check | Development | Holdout |
|---|---:|---:|
| Cases with identical schedules on repeat, fixed synthetic identity | 5/5 | 5/5 |
| Matched objective labels and priority / expected | 24/24 | 13/13 |
| Correct preferred objectives | 6/6 | 3/3 |
| Required objectives before preferred | 5/5 | 5/5 |
| Catalog hits / returned and expected direct IDs | 24/24 | 13/13 |
| Prerequisites present and earlier | 13/13 | 7/7 |
| Weekly limits respected | 22/22 | 20/20 |
| Alternative groups correct | 2/2 | 1/1 |
| Mandatory groups with correct unmet members | 3/3 | 1/1 |
| Duplicate sessions | 0/28 | 0/16 |
| Approved scheduled resources including project templates | 22/22 | 12/12 |
| Valid evidence ID references | 10/10 | 5/5 |
| Administrative learning misclassifications | 0/1 | No such case |
| Documentation-only routing | No such case | 2/2 |
| First completion counted on nonempty plans | 5/5 | 4/4 |

All 37 returned objective labels matched the 37 expected normalized terms and priorities, including deferred and documentation objectives. The unsupported extra-label rate was 0/37. Administrative review is separate. Direct lookup precision and recall were both 37/37 against a manual lesson-key crosswalk added after the initial planner run. This measures indexing on the covered labels, not schedule coverage, semantic ranking or educational utility. Six projects were scheduled. The full-stack case had only two available hours and no complete path fit. A skipped or deferred session does not count toward completion.

The final replay wrote results before interruption. Recovery collected its successful exit and used scripts.verify9 to validate saved materials, fingerprints, session hours, references, dependency order, screenshot presence, OpenAPI equality and historical hashes without generating another plan.

## Regression and security

- Initial baseline 674 offline Python passes and three skips, two integrations and 47 frontend passes.
- Final 701 offline Python passes with three skips, two cached MiniLM passes (700 deselected), 52 frontend passes. Total 755 passes with zero failures. This includes existing RAG tests. pip check, TypeScript, ESLint, production build and Git whitespace checks passed. OpenAPI and TypeScript generation ran. The frontend test environment emitted a Node localStorage warning.
- Phase 8.3 development, holdout and retrieval counters matched the historical metrics. Phase 8.3.1 parsing and ranked evidence counts matched, including 13 preserved tokens, five spacing corrections, four wraps and eight title checks. All seven Phase 8.2 revision comparisons completed. Progress and regeneration tests compare the entire analysis before and after writes. Stale, expired, deleted and cross-analysis requests were tested.
- Edge passed 12 workflows covering support, DevOps prerequisites, data engineering, supported alternatives, deferral, resources, completion, regeneration, stale revision, administrative handling, download and mobile navigation. Three views at 1440, 1024, 768 and 375 pixels produced 12 successful captures. Six axe scans at the widest and narrowest widths reported zero violations. An earlier run timed out selecting duration. The final runner uses the accessible role and name. The earlier failure screenshot is retained separately.
- The guarded replay observed zero HTTPS calls. Browser provider transport was disabled and the controlled call log was empty. No live Groq request. No permanent user storage. SHA-256 comparison verified all 1,080 pre-existing output files. Baseline, generated plans, evaluation logs, screenshots and test data outputs are ignored by Git.

## Performance

Local workstation timings in milliseconds. Catalog load 20.000 and graph reconstruction 0.233 were single measurements. Medians were 0.073 for classification, 0.0014 for direct lookup, 0.161 for full local planning, 0.094 for repeated generation and 0.034 for progress calculation including model validation. The final six browser generation actions took 57.82–141.47 ms from before clicking through availability of the export button, median 68.19 ms. Two API progress writes took 3.45 and 2.00 ms. These are small synthetic runs without production load. They exclude the initial resume analysis and MiniLM startup from roadmap timing.

## Reproduce in PowerShell

From the root with installed project dependencies, cached MiniLM, frontend dependencies and Edge. Prefer the read-only check for this workspace. It requires the existing ignored output inventory and Phase 9 measurements. The full replay writes only Phase 9 artifacts. Preserve a copy of this run before deliberately refreshing it. The historical comparison requires the original ignored baseline files in place.

~~~powershell
$p = '.venv/Scripts/python.exe'
$env:HF_HUB_OFFLINE = '1'
$env:CAREERLENS_LIVE = '0'
$env:PYTHONUTF8 = '1'
Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
Remove-Item Env:CAREERLENS_INTEGRATION -ErrorAction SilentlyContinue
& $p -m scripts.verify9
& $p -m pip check
& $p -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION = '1'
& $p -m pytest -q -m integration --tb=short
Remove-Item Env:CAREERLENS_INTEGRATION
& $p -m scripts.evaluate9
& $p -c "import json,pathlib;from backend.app.main import app;pathlib.Path('docs/openapi.json').write_text(json.dumps(app.openapi(),indent=2,sort_keys=True,ensure_ascii=False)+chr(10),encoding='utf8')"
Push-Location frontend
npm.cmd run generate
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Pop-Location
& $p -m scripts.browser73 --mode nlp --phase9
& $p -m scripts.verify9
git diff --check c3b5fb8 HEAD
git status -sb
git remote
~~~

The Phase 9 output root contains baseline fingerprints, datasets, knowledge_base, prerequisites, development and holdout comparisons, roadmaps, comparisons/counts.json, diagnostics/integrity.json, performance/median-ms.json, reports, screenshots and isolated replay83 and replay831 directories.

## Acceptance and limits

Functional workflow, relationship handling, budget checks, source grounding, revision lifecycle, existing regressions and controlled browser verification passed within the tested scope. External personalization and live evaluation are deferred. There is no persistent progress account or plan import. Default retention is 15 minutes even for a multiweek schedule. Export before expiry or scope change. Catalog coverage is finite, costs refer only to included materials, and whole-hour estimates are uncalibrated. The role is a label. Preferences use duration, weekly hours, self-reported level, practice format and per-skill choices. There is no separate application date or paid-course filter. No independent educator assessment, cross-browser coverage, mastery guarantee or production load claim. Phase 10 has not started.
