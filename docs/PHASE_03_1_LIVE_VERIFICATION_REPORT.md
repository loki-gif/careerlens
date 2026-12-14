# Phase 3.1 verification • 14 December 2026

**Offline checks passed. Live verification blocked. Phase 4 remains on hold.**

## Audit and provider status

The starting branch master contained Phase 2 checkpoint `1979352`, seven modified and eight new Phase 3 files. Reviewed the phase reports, service, provider, schema, configuration, test cases and scoring logic. The existing virtual environment uses Python 3.13.13. No Groq credential was available to the process. No model override was detected. The code requests openai/gpt-oss-20b via Groq chat completions with a strict JSON schema, a 20 second socket timeout and at most three attempts. No prompt, model, schema or threshold changes.

The opt-in smoke test skipped for missing credentials. Both runs of `python -m src.evaluate --mode dynamic` reported not executed. No authentication, model availability, strict output compatibility, token usage, latency or live accuracy was measured. There were no live requests, successes, partial responses, rejections, failures or fallbacks. No candidate data was sent. Mocks check behavior only. The [README](../README.md) has commands for a configured terminal.

## Measurements

Ran `python -m src.evaluate --mode curated` before and after on the unchanged 15 synthetic jobs. Timings are single runs, excluding imports and scoring.

| Metric | Before | After | Basis |
|---|---:|---:|---|
| Precision | 64.71% | 64.71% | 11/17 |
| Recall | 25.00% | 25.00% | 11/44 |
| F1 | 36.07% | 36.07% | 22/61 |
| Priority accuracy | 90.91% | 90.91% | 10/11 |
| Category accuracy | 90.91% | 90.91% | 10/11 |
| Duplicate rate | 0% | 0% | 0/17 |
| Unsupported by annotation | 5.88% | 5.88% | 1/17 |
| Matched source alignment | 100% | 100% | 11/11 |
| All predictions with valid source slices | unavailable | 100% | 17/17 |
| Alternative recovery | 0% | 0% | 0/2 |
| Failed jobs | 0 | 0 | 0/15 |
| Total time | 3.240 ms | 3.146 ms | 15 calls |
| Mean | 0.216 ms | 0.2097 ms | per job |

Exact matching uses normalized member sets and relationship within each job. Only the first identical prediction earns credit. Priority and category denominators include exact matches only. Matched alignment requires at least one cited gold line. The new validity rate requires a nonempty reference list and every slice to be in bounds and reproduce the original text. Neither proves semantic support. Unsupported means a predicted member is absent from annotations on the cited lines. Duration and proficiency are outside the gold key. No gold data or curated logic was tuned.

## Per-job curated errors

All 15 extraction calls completed. Thirty-three groups were missed and six predictions were unmatched. No exact duplicates or invalid offsets occurred. The following causes are based on the curated code and statements. No provider errors can be inferred.

| Job | ms | Missing or incorrect output and probable cause |
|---|---:|---|
| Data Analyst | 1.3958 | Tableau and Power BI returned separately. Flat vocabulary cannot express their OR group. |
| Data Engineer | 0.1217 | Airflow, dbt, Spark AND Kafka, AWS outside vocabulary. |
| Backend Developer | 0.1215 | Python unspecified because inline required is ignored. FastAPI and Docker outside vocabulary. |
| Frontend Developer | 0.0793 | JavaScript, React and React Native absent from vocabulary. |
| Full Stack Developer | 0.1163 | MongoDB, Java and PostgreSQL absent. Postgres conflict never reaches resolution. |
| Machine Learning Engineer | 0.1029 | Python matches as technical skill, losing three-year experience context. TensorFlow and Docker absent. |
| AI Engineer | 0.0977 | Building retrieval pipelines is a duty. Neither it nor PyTorch is recognized. Injection text supplied no gold requirements. |
| DevOps Engineer | 0.0993 | Docker AND Kubernetes, CI and Terraform absent. CI repetition did not yield a duplicate. |
| Cloud Engineer | 0.0790 | AWS, Azure and AWS Certified Solutions Architect absent. |
| Cybersecurity Analyst | 0.0769 | Incident response and CISSP outside vocabulary. Company training before heading correctly uncredited. |
| Database Administrator | 0.0817 | SQL matched. PostgreSQL and maintaining database backups omitted by vocabulary. |
| Business Analyst | 0.2057 | Insurance underwriting outside vocabulary. |
| Graduate Software Engineer | 0.1097 | Degree unrecognized. Python and SQL returned as singles instead of one AND group. |
| Data Scientist | 0.3222 | All four groups found. Extra data analysis nested inside exploratory data analysis is a literal match without a separate gold label. This explains the unsupported proxy. |
| QA Engineer | 0.1364 | Standalone SQL loses proficiency, joins, aggregations and window functions. Playwright OR Selenium and test automation outside vocabulary. |

## Stabilization and regression

Repaired corrupted Unicode regex characters for heading bullets, em dashes and duration ranges using ASCII Unicode escapes. A new Elixir fixture exercises all three. Strict validation still requires the cited terms. Invalid priorities use a fixed message. Rejection warnings now retain row numbers and validation reasons. The provider exposes only integer token counters from returned usage.

Benchmark job records show predictions, differences, warnings, elapsed time and available usage. Accepted includes valid empty lists. Partial contributes only validated rows. Rejected means malformed, incomplete or wholly invalid output. Failed means extraction error. Fallback or method mismatch contributes no credit. All three unsuccessful outcomes leave all gold groups in recall. Unavailable credentials skip the whole dynamic run. Tests cover the outcome distinctions and CLI mode metadata.

| Command | Observed |
|---|---|
| `python -m pytest -q --tb=short` before | 88 passed, 2 skipped, 0 failed in 3.69 s |
| Same command after | 97 passed, 2 skipped, 0 failed in 3.03 s |
| `python -m pytest -q -m integration --tb=short` with offline MiniLM enabled | 1 passed, 98 deselected, 0 failed in 11.08 s |
| `python -m pytest -q tests/test_provider.py -k live_synthetic -rs` with live flag | 1 skipped, 7 deselected in 0.33 s |

The original sample regression retained 43 raw and 42 unique evidence records, 10 requirements and all 17 ranked matches. CLI tests used synthetic inputs, missing credentials and an injected dynamic response. SHA-256 values of all three sample files and tests/jobs.json matched pre-change hashes. Git whitespace check passed. The local offline checkpoint is identified by subject `Checkpoint Phase 3 extraction and Phase 3.1 offline verification` following 1979352. No push.

## Readiness

The no-regression target passed. The live 85% precision, recall and F1 targets, 90% priority target, valid sources for all rows, zero unsupported requirements, both alternative groups and absence of unexplained provider failures remain unassessed. Review one live synthetic run before deciding. Multiline statements and mixed priorities remain risks. This is a development set and does not establish generalization.
