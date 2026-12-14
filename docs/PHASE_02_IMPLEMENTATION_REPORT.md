# Phase 2 implementation report

14 December 2026

## Audit before editing

The supplied folder held 20 Python scripts, an empty tests directory, a Python 3.13 virtual environment, two resume samples and one job TXT. Both `git status -sb` and `git ls-files` failed because no Git repository was present. Prior edits and tracking status cannot be determined. File hash prefixes were recorded before edits. All three sample hashes remained unchanged. No Git initialization or publication was performed.

There was no dependency manifest, package initializer, pytest configuration, root ignore file, README or status document. The existing environment had pypdf 7.3.1, python-docx 1.2.0, scikit-learn 1.10.0, sentence-transformers 6.3.0, torch 2.15.0 and numpy 2.5.5. Pytest was missing. Runtime manifests list direct imports and allow compatible newer releases. This is not a lockfile.

### Original functions and dependencies

| Module | Interface and behavior |
|---|---|
| extract_text | `extract_text(file_path)` dispatches to pathlib, pypdf or python-docx. Missing, unsupported and unreadable text raised exceptions without document role. |
| text_cleaning | `clean_text(text)` repairs hyphenation and normalizes whitespace while retaining lines. |
| skill_extraction, requirement_extraction | `extract_skills(text)` performs curated regex matching. `extract_requirements(job_text)` cleans again and returns three lists in priority order. |
| evidence_classifier | `normalize_text(text)`, `detect_heading(line)`, `detect_sections(resume_text)`, `contains_skill(text, skill)` and `classify_skill_evidence(resume_text, skill)` support section-based exact matching. |
| evidence_extraction | `split_into_sentences(text)` joins wrapped lines. `find_skill_evidence(resume_text, skill)` uses classifier sections and normalization. |
| evidence_attribution | `is_bullet_line(line)`, `remove_bullet(line)`, `parse_project_and_experience(resume_text)` and `find_attributed_evidence(resume_text, skill)` use classifier headings and sentence splitting. |
| structured_evidence | `is_header_or_contact_information(sentence)` filters summary lines. `extract_structured_evidence(resume_text)` combines sections, sentences and attributed records. |
| semantic_matching, match_classifier | `SemanticMatcher(model_name="all-MiniLM-L6-v2")` loaded immediately. `calculate_similarity(job_requirements, resume_evidence)` encoded both lists, ranked sklearn cosine scores and called `classify_similarity(score)`. |
| compare_skills | `print_comparison(category, skills)` relied on global sample text and repeated exact and attribution searches. |

The main script `semantic_resume_test.py` used fixed `data/sample_resumes/ai_ml.pdf` and `data/sample_job_descriptions/sample_job.txt` paths. The sample reader also referenced `data/sample_resumes/sample_resume.txt`. Comparison, inspection, debugging, extraction and demonstration scripts used fixed paths or inline examples. Bare sibling imports assumed direct script execution. Several imports ran full demonstrations. Four test-prefixed scripts and embedding demonstrations printed examples without assertions. The classifier demo duplicated PDF reading and the embedding demo independently loaded weights. Exact searches repeat normalization and regex logic. The original pipeline removed duplicates by text alone and printed results directly. No consistent service failure boundary existed.

## Pre-change baseline and regression

Executed the unchanged entry point under the existing interpreter using `runpy.run_path('src/semantic_resume_test.py', run_name='__main__')` with `src` on the import path, offline Hub mode and stdout captured in memory. This allowed inspection of script variables without publishing private text. Sandbox interpreter access initially failed. The approved run succeeded. The Hub warned that online metadata was unavailable in offline mode and reused the cached commit. No pipeline errors.

43 structured records, 42 unique, 10 requirements, 17 matches. Each cell lists zero-based unique evidence index, score and classification initial. S means strong, M moderate and W weak. A dash means no evidence retrieved under this configuration. No unspecified requirements.

| Priority | Skill | Ranked matches |
|---|---|---|
| Required | python | 0 .6236 M, 28 .4456 M, 13 .4152 M |
| Required | sql | 0 .5654 M, 28 .3629 W |
| Required | tableau | — |
| Required | power bi | — |
| Required | data analysis | 26 .5496 M, 23 .5280 M, 4 .5039 M |
| Required | data cleaning | 26 .6534 S, 4 .4945 M, 23 .3998 W |
| Required | exploratory data analysis | 26 .7244 S, 23 .6716 S, 4 .4816 M |
| Required | communication | — |
| Required | problem solving | — |
| Preferred | machine learning | 27 .5439 M, 1 .5386 M, 20 .4954 M |

The regression reproduced the table and record counts. Three strong, twelve moderate and two weak matches. Cloud deployment falls outside the curated vocabulary. These results measure consistency only.

## Architecture and choices

The CLI and legacy sample now call `analyze_documents`, which reads each file and delegates to `analyze_texts`. The job extractor retains ownership of cleaning. Frozen evidence dataclasses allow ordered deduplication on all four fields. Equal statements from different sources survive. Each result pairs a requirement with its matches. Source text is nullable because curated matching returns canonical labels without original spans. The model identifier lives in `metadata.config.model_name`. Callers injecting an encoder should configure its identifier.

Configuration enforces positive integer K and ordered thresholds. Retrieval and classification use unrounded similarities. Defaults remain experimental. A lock and two-entry process-local LRU avoid repeated model construction. Local model weights may persist on disk. No document embeddings are cached. Empty text raises DocumentError. Empty extraction yields warnings and skips inference. A filtered-out requirement keeps its empty match list. ModelLoadError and AnalysisError preserve causes while CLI messages omit input contents. JSON files use exclusive creation to prevent accidental overwrite.

## File inventory

Created `.gitignore`, `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, `README.md`, `docs/PHASE_02_IMPLEMENTATION_REPORT.md`, `docs/PROJECT_STATUS.md`, `src/{__init__,analysis_service,config,schemas,cli}.py` and `tests/{test_processing,test_semantics,test_service,test_sample}.py`.

Modified in `src/` (all Python)
- Package imports, validation and matching changed in `extract_text`, `evidence_attribution`, `evidence_extraction`, `requirement_extraction`, `structured_evidence`, `semantic_matching` and `match_classifier`.
- `semantic_resume_test` delegates to the CLI. `embedding_test` shares the loader.
- Execution guards added to `compare_skills`, `debug_sections`, `inspect_resume`, `job_skill_extraction`, `test_cleaning`, `test_evidence_classifier`, `test_match_classifier` and `test_semantic_matching`. Run historical demonstrations by direct path.

## Verification

From the workspace root using `.venv/Scripts/python` and offline Hub mode for analysis

- `python -m pip install pytest --disable-pip-version-check -q` succeeded in the existing environment.
- `python -m compileall -q src` emitted no diagnostics.
- `python -m pytest -q --tb=short` gave 38 passed, 0 failed, 1 skipped in 2.61s. Synthetic encoders cover offline paths. PDF tests include mocked pages and a real blank PDF.
- With `CAREERLENS_INTEGRATION=1`, `python -m pytest -q -m integration --tb=short` gave 1 passed, 0 failed, 0 skipped in 12.67s. This ran before the unit files were added.
- `python src/semantic_resume_test.py` reported 10 / 43 / 42 / 17. `python -m src.cli --resume data/sample_resumes/ai_ml.pdf --job data/sample_job_descriptions/sample_job.txt --format json` piped into a JSON parser yielded the same totals, default config and no analysis warnings. File writing was verified on synthetic inputs.

## Risks, exclusions and next phase

Single-pair coverage, model revision drift, heading order, repeated headings, cross-priority duplicates, short statements and heuristic wrapping limit generalization. Contact filtering is incomplete. Keep samples, reports and exception chains private. Ignore rules do not untrack files. Fresh installation and every historical demo were not tested.

Phase 2 excludes OCR, LLM extraction, scoring, rewriting, recommendations, UI, API, authentication, persistence, distributed caching, vector stores and deployment infrastructure. Phase 3 should evaluate dynamic extraction on annotated, de-identified jobs, populate source text and measure requirement and priority accuracy separately from retrieval.
