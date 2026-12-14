# Phase 3 implementation and evaluation

14 December 2026

## Baseline and workspace

Reviewed the Phase 2 documentation, service, schemas, configuration, curated extraction, matcher, CLI and tests. Existing source hash prefixes matched the prior workspace. Before functional changes, `python -m pytest -q --tb=short` passed 38 with one skipped in 3.16 s. With offline cached weights and CAREERLENS_INTEGRATION=1, `python -m pytest -q -m integration --tb=short` passed one with 38 deselected in 11.35 s. No failures.

Git metadata was absent. Existing ignore rules cover data, private documents, environments, credentials, caches and exports. Initialized Git and reviewed 36 staged code, test, manifest and documentation files. The contact-pattern scan matched a synthetic example in test_processing.py. No private files were staged. Local checkpoint `1979352` uses a nonpersonal identity. No remote or push. The sandbox and desktop use different Windows identities. Git commands used a command-scoped safe.directory for this workspace without changing global trust. If Git reports dubious ownership, run `git -c safe.directory=C:/Users/redba/OneDrive/Desktop/CareerLens status -sb` for this reviewed directory.

## Data flow

`analyze_documents` and `analyze_texts` use `extract_job`. The job-only entry point returns requirements and extraction metadata. Existing evidence, encoder reuse and matching remain intact.

- Curated delegates to the original parser and preserves its ordering, priority rules and independent vocabulary hits. It adds best-effort original line matches and broad categories. Cleaned or wrapped phrases can lack source references.
- Dynamic requires a provider. Provider failures and all-invalid nonempty lists raise ExtractionError. Successful empty arrays are allowed. Mixed results keep validated rows with warnings.
- Auto reports the attempted provider/model, actual method, fallback boolean and reason. The default provider checks credentials before any network request. No provider is constructed in curated mode.

Metadata adds mode, method, populated priority/category counts, warnings and elapsed milliseconds. Each requirement keeps a deterministic positional ID within its result, normalized text, priority, category, method, terms, relation, optional literal duration and proficiency, first source, source references and any evaluation caveat. Offsets are Python character positions in extracted input, zero-based and end-exclusive. IDs can change if earlier requirements change.

## Provider and privacy

The Provider protocol accepts a map of numbered job lines. Groq uses standard library HTTPS, [Chat Completions](https://console.groq.com/docs/api-reference) and [strict structured output](https://console.groq.com/docs/structured-outputs) with openai/gpt-oss-20b by default. See the [README](../README.md) for GROQ_API_KEY and GROQ_MODEL configuration. No SDK, tools, redirects, resume arguments or embedding inputs. The 20 second socket timeout applies per operation. Up to three attempts use 1 and 2 second backoffs on timeouts, network faults, 408, 429 and selected server errors. Authentication and malformed payload failures stop immediately.

The system instruction requests explicit candidate qualifications and duties only. A separate JSON user message contains eligible job lines. Common contact, benefit, company, equal-opportunity and injection patterns are filtered. Review and de-identify inputs before external use. Filters cannot guarantee anonymity or catch every adversarial phrase. Model output never controls tools, code, credentials or configuration.

## Validation and normalization

The provider selects existing line numbers instead of inventing quotes or offsets. Local validation checks exact fields, enums, term boundaries, ordered nonoverlapping spans, relation cardinality, connectors, explicit duration and level, and selected credential cues. The original line and offsets are reconstructed locally. Unsupported rows are rejected. Verbatim selection precedes case and whitespace normalization and alias mapping (Postgres, Amazon Web Services, exploratory data analysis and continuous integration map to PostgreSQL, AWS, EDA and CI). Alias equivalence cannot add a certification.

Dynamic priorities follow repeated and reordered headings with explicit inline overrides and unspecified default. Local decisions override model labels with warnings. Merge on unordered normalized terms, relationship, duration and proficiency. Preserve source occurrences. Required outranks preferred, then unspecified. Explicit conflicts generate warnings. Category disagreement retains the first label with a warning. Curated parsing retains its legacy limitations.

One ANY_OF or ALL_OF group becomes one embedding query joined by “or” or “and”. SINGLE uses one term. Similarity cannot confirm each member, duration, proficiency, education or certification. Duration and proficiency remain separate fields. No overall scoring.

## Synthetic benchmark

`tests/jobs.json` contains 15 manually authored synthetic job cases and 44 groups defined before extraction runs. Kept under tests because data is private and ignored. Each array contains role, job and annotations. The role is descriptive and excluded from inference. An annotation contains a term expression, priority code, category code and one or more one-based supporting lines. The pipe denotes alternatives, ampersand denotes conjunction and plain text denotes a single concept. Preserve listed capabilities as members. Repeated aliases count once, with required winning explicit conflicts. Exclude employer copy, benefits and embedded model instructions.

R/P/U mean required, preferred and unspecified. Category codes T/P/E/B/R/D/C/S mean technical, tool or platform, experience, education, responsibility, domain, certification and soft skill. The benchmark measures group identity separately from attributes. Duration and level are tested offline but are not scored in this benchmark.

`python -m src.evaluate --mode curated` measured the following micro totals. Exact matches require equal normalized unordered members and relationship within a job, with one prediction credited per gold key. Failed jobs retain all gold groups in recall. Zero denominators return null.

| Metric | Curated | Denominator or rule |
|---|---:|---|
| Precision | 64.71% | 11 matches / 17 predictions |
| Recall | 25.00% | 11 / 44 annotations |
| F1 | 36.07% | 2 × 11 / (17 + 44) |
| Priority accuracy | 90.91% | 10 / 11 matched groups |
| Category accuracy | 90.91% | 10 / 11 matched groups |
| Duplicate rate | 0% | 0 repeated prediction keys / 17 |
| Unsupported rate | 5.88% | 1 / 17 predictions with a member absent from gold on cited lines |
| Source grounding | 100% | 11 / 11 matches cite at least one correct line with matching source slice |
| Alternative accuracy | 0% | 0 / 2 annotated ANY_OF groups recovered |
| Extraction failures | 0 | 15 jobs attempted |
| Extraction time | 2.961 ms | Sum of extraction calls, one run excluding imports and scoring |

Unsupported rate is an annotation-based proxy. It can count a vocabulary mismatch and does not establish model hallucination. Split alternatives can be supported terms yet fail group matching. A small synthetic suite cannot establish production performance.

`python -m src.evaluate --mode dynamic` returned “not executed (missing key)”. All live metrics remain unmeasured. No paid requests or mock-derived accuracy numbers.

## Final verification

- `python -m pytest -q --tb=short` passed 88, failed 0, skipped 2 in 2.52 s. MiniLM and live Groq are opt-in. An early run exposed variable elapsed_ms in the CLI equality test. Its clock is now fixed during that test while preserving full assertions.
- `python -m pytest -q -m integration --tb=short` with CAREERLENS_INTEGRATION=1 and offline Hub mode passed 1, failed 0, skipped 0, deselected 89 in 8.76 s. Cached model metadata warning only. Sample rankings and four-decimal scores reproduced Phase 2.
- Sample CLI with `--extraction-mode curated --format json` returned 9 required, 1 preferred, 43 records, 42 unique and 17 matches with no fallback. Original breakdown remains 3 strong, 12 moderate, 2 weak and four empty groups. MiniLM, 0.35/0.40/0.65 and K=3 remain experimental.

## Files and follow-up

Created src/dynamic_requirement_extraction.py, src/extraction.py, src/provider.py, src/evaluate.py, tests/jobs.json, tests/test_dynamic.py, tests/test_provider.py and this report. Modified README.md, docs/PROJECT_STATUS.md, src/analysis_service.py, src/config.py, src/schemas.py, src/cli.py and tests/test_service.py.

Single-line alignment, restricted duration formats, qualifier scope, false positives in content filters, mixed inline priorities and nested logic remain limitations. The provider can omit requirements or assign an incorrect category despite literal grounding. No live model availability or quality claim. Verify live synthetic extraction first. For Phase 4 build labeled member-level evidence retrieval tests, compare retrieval methods and calibrate against held-out data before considering scoring.
